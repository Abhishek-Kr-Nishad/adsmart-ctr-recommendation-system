import os
import json
import logging
import pandas as pd
from celery import shared_task
from django.conf import settings
from dashboard.models import ProcessingLog
from products.models import Product
from reviews.models import Review
from reviews.services import ReviewService
from ml.preprocessing import ETLPipeline, TextPreprocessor
from ml.embeddings import EmbeddingService
from ml.vector_store import FAISSVectorStore

logger = logging.getLogger(__name__)

@shared_task
def run_etl_pipeline_task(reviews_file_path, meta_file_path, job_id_str=None, chunk_size=1000):
    """
    Celery task running the chunked ETL pipeline.
    Steps:
    1. Parse and upsert products from meta file.
    2. Read review files in chunks.
    3. Clean and analyze sentiment.
    4. Bulk insert reviews to PostgreSQL.
    5. Generate text embeddings in batches.
    6. Add embeddings to FAISS mapping vector IDs to review DB primary keys.
    """
    logger.info(f"Starting Celery ETL Task. Reviews: {reviews_file_path}, Meta: {meta_file_path}")
    
    # Initialize log entry
    log_entry = None
    if job_id_str:
        try:
            log_entry = ProcessingLog.objects.get(job_id=job_id_str)
            log_entry.status = "IN_PROGRESS"
            log_entry.save()
        except ProcessingLog.DoesNotExist:
            pass
            
    try:
        # Step 1: Ingest Product Metadata (in chunks to avoid memory overhead)
        if os.path.exists(meta_file_path):
            logger.info("Ingesting product metadata file...")
            meta_chunks = pd.read_json(meta_file_path, lines=True, chunksize=chunk_size)
            
            for m_chunk in meta_chunks:
                product_objects = []
                for _, row in m_chunk.iterrows():
                    parent_asin = row.get("parent_asin")
                    if not parent_asin:
                        continue
                        
                    # Extract categories (can be nested list or string)
                    categories = row.get("category", [])
                    if isinstance(categories, str):
                        categories = [categories]
                        
                    # Extract description
                    desc_list = row.get("description", [])
                    desc = " ".join(desc_list) if isinstance(desc_list, list) else str(desc_list)
                    
                    price = row.get("price", "0.00")
                    # Clean price string e.g. "$14.99" -> 14.99
                    if isinstance(price, str):
                        price = price.replace("$", "").replace(",", "").strip()
                        try:
                            price = float(price)
                        except ValueError:
                            price = 0.00
                            
                    prod_obj = Product(
                        asin=parent_asin,
                        title=row.get("title", "Product Details")[:500],
                        brand=row.get("brand", "Generic Brand"),
                        category=categories,
                        description=desc,
                        image_url=row.get("image_url", ""),
                        average_rating=float(row.get("average_rating", row.get("overall", 4.0))),
                        review_count=int(row.get("review_count", 1)),
                        price=price
                    )
                    product_objects.append(prod_obj)
                    
                # Bulk update or create
                # PostgreSQL ignore conflicts makes this extremely fast and safe
                Product.objects.bulk_create(product_objects, ignore_conflicts=True)
                
            logger.info("Product metadata ingestion complete.")
        else:
            logger.warning(f"Metadata file not found at {meta_file_path}. Processing reviews directly.")

        # Step 2: Ingest Reviews using chunk-based processing
        embedding_service = EmbeddingService()
        vector_store = FAISSVectorStore(
            index_path=settings.FAISS_INDEX_PATH,
            dimension=settings.FAISS_DIMENSION
        )
        
        # We define a custom callback for review chunk processing
        def chunk_processing_callback(df):
            # Transcribe to dict
            records = df.to_dict(orient="records")
            
            # Resolve unique products and filter reviews that belong to existing products
            # Bulk insert reviews into DB (this resolves sentiment dynamically)
            inserted_count = ReviewService.bulk_insert_reviews(records)
            logger.info(f"Bulk inserted {inserted_count} reviews into PostgreSQL database.")
            
            # Fetch the reviews we just inserted in this chunk (based on text & overall ratings)
            # This allows retrieving their DB primary keys
            # To be efficient, we filter reviews that match reviewerID and parent_asin of this chunk
            reviewer_ids = [r["user_id"] for r in records]
            asins = [r["parent_asin"] for r in records]
            
            # Retrieve inserted reviews to map IDs with embeddings
            db_reviews = Review.objects.filter(
                reviewer_id__in=reviewer_ids,
                product__asin__in=asins,
                embedding_generated=False
            ).select_related("product")
            
            if not db_reviews:
                return
                
            # Match reviews with their raw texts
            texts_to_embed = []
            review_db_ids = []
            reviews_to_update = []
            
            for r in db_reviews:
                texts_to_embed.append(r.review_text or "")
                review_db_ids.append(r.id)
                r.embedding_generated = True
                reviews_to_update.append(r)
                
            # Generate Embeddings in batch
            embeddings = embedding_service.generate_embeddings(texts_to_embed)
            
            # Store in FAISS
            vector_store.add_vectors(review_db_ids, embeddings)
            
            # Batch update the reviews to mark embedding_generated = True
            Review.objects.bulk_update(reviews_to_update, ["embedding_generated"])
            
            # Update processing log
            if log_entry:
                log_entry.processed_chunks += 1
                log_entry.total_records += inserted_count
                log_entry.save()

        # Run pipeline
        pipeline = ETLPipeline(
            file_path=reviews_file_path,
            chunk_size=chunk_size,
            checkpoint_path=os.path.join(settings.BASE_DIR.parent, "data", f"etl_checkpoint_{job_id_str}.json")
        )
        
        pipeline.run(process_callback=chunk_processing_callback)
        
        # Save FAISS index
        vector_store.save()
        
        if log_entry:
            log_entry.status = "SUCCESS"
            log_entry.save()
            
        logger.info("Celery ETL Ingestion Task completed successfully.")
        return {"status": "SUCCESS", "records_processed": log_entry.total_records if log_entry else 0}
        
    except Exception as e:
        logger.exception(f"Error executing ETL pipeline task: {e}")
        if log_entry:
            log_entry.status = "FAILED"
            log_entry.error_message = str(e)
            log_entry.save()
        raise e
