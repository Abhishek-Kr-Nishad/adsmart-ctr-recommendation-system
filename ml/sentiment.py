import logging
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

# Ensure VADER lexicon is downloaded
try:
    nltk.data.find("sentiment/vader_lexicon")
except LookupError:
    nltk.download("vader_lexicon", quiet=True)

class SentimentAnalyzer:
    def __init__(self):
        self.sia = SentimentIntensityAnalyzer()

    def analyze(self, text):
        """
        Analyzes the text and returns a tuple of (sentiment_label, sentiment_score).
        sentiment_score ranges from -1.0 to 1.0.
        sentiment_label is one of 'POSITIVE', 'NEGATIVE', 'NEUTRAL'.
        """
        if not isinstance(text, str) or not text.strip():
            return "NEUTRAL", 0.0
            
        try:
            scores = self.sia.polarity_scores(text)
            compound_score = scores.get("compound", 0.0)
            
            if compound_score >= 0.05:
                label = "POSITIVE"
            elif compound_score <= -0.05:
                label = "NEGATIVE"
            else:
                label = "NEUTRAL"
                
            return label, compound_score
        except Exception as e:
            logger.error(f"Error in sentiment analysis: {e}")
            return "NEUTRAL", 0.0

    def analyze_batch(self, texts):
        """
        Analyzes a batch of texts for higher efficiency.
        """
        results = []
        for text in texts:
            results.append(self.analyze(text))
        return results
