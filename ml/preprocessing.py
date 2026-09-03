import re
import os
import time
import json
import logging
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from bs4 import BeautifulSoup

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Ensure NLTK data is downloaded
try:
    nltk.data.find("corpora/stopwords")
except LookupError:
    nltk.download("stopwords", quiet=True)
try:
    nltk.data.find("corpora/wordnet")
except LookupError:
    nltk.download("wordnet", quiet=True)
try:
    nltk.data.find("corpora/omw-1.4")
except LookupError:
    nltk.download("omw-1.4", quiet=True)

class TextPreprocessor:
    def __init__(self):
        self.stop_words = set(stopwords.words("english"))
        self.lemmatizer = WordNetLemmatizer()
        
    def remove_html(self, text):
        if not isinstance(text, str):
            return ""
        # Fast regex first, fallback to BeautifulSoup for safety
        text = re.sub(r"<[^>]+>", "", text)
        if "&" in text:
            text = BeautifulSoup(text, "html.parser").get_text()
        return text

    def remove_urls(self, text):
        if not isinstance(text, str):
            return ""
        return re.sub(r"https?://\S+|www\.\S+", "", text)

    def remove_emojis(self, text):
        if not isinstance(text, str):
            return ""
        # Remove non-ASCII and symbols that are typically emojis/special chars
        # Keeping basic letters, numbers, and common punctuation
        return re.sub(r"[^\x00-\x7F]+", "", text)

    def clean_text(self, text):
        if not isinstance(text, str):
            return ""
        text = self.remove_html(text)
        text = self.remove_urls(text)
        text = self.remove_emojis(text)
        
        # Lowercase and normalize spaces
        text = text.lower().strip()
        
        # Remove special characters but keep alphanumeric and spaces
        text = re.sub(r"[^a-zA-Z0-9\s]", "", text)
        
        # Stopwords & Lemmatization
        words = text.split()
        cleaned_words = [
            self.lemmatizer.lemmatize(word)
            for word in words
            if word not in self.stop_words
        ]
        
        return " ".join(cleaned_words)


class ETLPipeline:
    def __init__(self, file_path, chunk_size=10000, checkpoint_path="data/etl_checkpoint.json"):
        self.file_path = file_path
        self.chunk_size = chunk_size
        self.checkpoint_path = checkpoint_path
        self.preprocessor = TextPreprocessor()
        os.makedirs(os.path.dirname(self.checkpoint_path), exist_ok=True)
        
    def load_checkpoint(self):
        if os.path.exists(self.checkpoint_path):
            try:
                with open(self.checkpoint_path, "r") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading checkpoint: {e}")
        return {"processed_chunks": 0, "total_records": 0}

    def save_checkpoint(self, processed_chunks, total_records):
        checkpoint = {
            "processed_chunks": processed_chunks,
            "total_records": total_records,
            "last_updated": time.time()
        }
        with open(self.checkpoint_path, "w") as f:
            json.dump(checkpoint, f, indent=4)
        logger.info(f"Checkpoint saved: Chunk {processed_chunks}, {total_records} records.")

    def validate_schema(self, df):
        # We expect a standard Amazon reviews schema or custom columns
        # Required reviews fields: parent_asin/asin, user_id/reviewerID, text/reviewText, rating/overall, etc.
        # Check mapping options for old/new Amazon formats
        required_cols = ["parent_asin", "user_id", "text", "rating", "title"]
        # Alternate mappings for standard raw files
        mapping = {
            "asin": "parent_asin",
            "reviewerID": "user_id",
            "reviewText": "text",
            "overall": "rating",
            "summary": "title",
            "helpful_vote": "helpful_votes",
            "verified": "verified_purchase"
        }
        df = df.rename(columns=mapping)
        
        for col in required_cols:
            if col not in df.columns:
                df[col] = "" # Fill missing column
                
        # Fill other fields if missing
        if "verified_purchase" not in df.columns:
            df["verified_purchase"] = False
        if "helpful_votes" not in df.columns:
            df["helpful_votes"] = 0
            
        df["verified_purchase"] = df["verified_purchase"].fillna(False).astype(bool)
        df["helpful_votes"] = df["helpful_votes"].fillna(0).astype(int)
        df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(5.0).astype(float)
        
        return df

    def run(self, process_callback=None):
        checkpoint = self.load_checkpoint()
        start_chunk = checkpoint["processed_chunks"]
        total_records = checkpoint["total_records"]
        
        logger.info(f"Starting ETL from chunk {start_chunk} for file: {self.file_path}")
        
        if not os.path.exists(self.file_path):
            logger.error(f"Data file not found at {self.file_path}")
            return
        
        # Estimate total lines for progress bar if possible
        total_lines = None
        try:
            with open(self.file_path, "rb") as f:
                total_lines = sum(1 for _ in f)
            logger.info(f"Total lines in dataset: {total_lines}")
        except Exception:
            logger.warning("Could not estimate total lines of input file.")

        start_time = time.time()
        
        # Read chunks
        chunk_iter = pd.read_json(self.file_path, lines=True, chunksize=self.chunk_size)
        
        for idx, chunk in enumerate(chunk_iter):
            if idx < start_chunk:
                continue
                
            chunk_start = time.time()
            
            # Step 1: Schema Validation & Mapping
            df = self.validate_schema(chunk)
            
            # Step 2: Handle Missing Values
            df = df.dropna(subset=["parent_asin", "user_id"])
            df["text"] = df["text"].fillna("")
            df["title"] = df["title"].fillna("")
            
            # Step 3: Remove Duplicates within chunk
            df = df.drop_duplicates(subset=["parent_asin", "user_id", "text"])
            
            # Step 4: Text Cleaning & Preprocessing
            df["cleaned_text"] = df["text"].apply(self.preprocessor.clean_text)
            
            # If a custom process callback is supplied (e.g. database upserts, model inferences), execute it
            if process_callback:
                try:
                    process_callback(df)
                except Exception as e:
                    logger.error(f"Callback error in chunk {idx}: {e}")
                    raise e
                    
            total_records += len(df)
            current_chunk = idx + 1
            self.save_checkpoint(current_chunk, total_records)
            
            # ETA computation
            chunk_duration = time.time() - chunk_start
            elapsed_time = time.time() - start_time
            if total_lines:
                processed_lines = current_chunk * self.chunk_size
                remaining_lines = max(0, total_lines - processed_lines)
                avg_chunk_time = elapsed_time / (current_chunk - start_chunk + 1)
                eta = (remaining_lines / self.chunk_size) * avg_chunk_time
                logger.info(f"Chunk {current_chunk} processed in {chunk_duration:.2f}s. "
                            f"Total processed: {processed_lines}/{total_lines}. "
                            f"ETA: {eta/60:.2f} minutes.")
            else:
                logger.info(f"Chunk {current_chunk} processed in {chunk_duration:.2f}s. Total records: {total_records}")
                
        logger.info(f"ETL pipeline finished in {(time.time() - start_time)/60:.2f} minutes. Total records processed: {total_records}")
        # Clear checkpoint file on completion
        if os.path.exists(self.checkpoint_path):
            os.remove(self.checkpoint_path)
            logger.info("ETL pipeline complete. Checkpoint file reset.")
