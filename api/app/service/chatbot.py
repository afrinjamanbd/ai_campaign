from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import numpy as np
import random


class FilterChatBot:
    def __init__(self):
        self.training_texts = [
            # Greetings
            "hi", "hello", "hey", "good morning", "good afternoon", 
            "good evening", "howdy", "greetings", "what's up", "whats up",
            "yo", "hiya", "hi there", "hello there", "hey there",
            
            # Farewells
            "bye", "goodbye", "see you", "take care", "farewell",
            "see you later", "catch you later", "gotta go", "have to go",
            "talk to you later", "bye bye", "later", "peace out"
        ]
        
        self.training_labels = [
            "greet", "greet", "greet", "greet", "greet",
            "greet", "greet", "greet", "greet", "greet",
            "greet", "greet", "greet", "greet", "greet",
            
            "bye", "bye", "bye", "bye", "bye",
            "bye", "bye", "bye", "bye", "bye",
            "bye", "bye", "bye"
        ]
        
        # Response templates
        self.greet_responses = [
            "Hello! How can I help you? 😊",
            "Hi there! How can I assist you today? 😊",
            "Hey! What can I do for you? 😊",
            "Greetings! How may I help you? 😊"
        ]
        
        self.bye_responses = [
            "Goodbye! Have a nice day! 👋",
            "See you later! Take care! 👋",
            "Farewell! Have a great day! 👋",
            "Bye! Come back anytime! 👋"
        ]
        
        # Confidence threshold
        self.confidence_threshold = 0.9
        
        self.pipeline = Pipeline([
            ('vectorizer', TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                max_features=100,
                strip_accents='unicode'
            )),
            ('classifier', MultinomialNB(alpha=0.1))
        ])
        
        # Train the model
        self.pipeline.fit(self.training_texts, self.training_labels)
    
    def predict_response(self, text: str) -> str:
        """
        Predicts and returns a response for the given text.
        
        Args:
            text: User input string
            
        Returns:
            str: Response string, or empty string if no confident prediction
        """
        if not text or not text.strip():
            return ""
        
        # Clean input
        text = text.strip().lower()
        
        # Get prediction probabilities
        try:
            probabilities = self.pipeline.predict_proba([text])[0]
            predicted_label = self.pipeline.predict([text])[0]
            confidence = np.max(probabilities)
            
            if confidence < self.confidence_threshold:
                return ""
            
            if predicted_label == "greet":
                return random.choice(self.greet_responses)
            elif predicted_label == "bye":
                return random.choice(self.bye_responses)
            else:
                return ""
                
        except Exception as e:
            print(f"Error in prediction: {e}")
            return ""
    
    def get_confidence(self, text: str) -> float:
        """
        Returns the confidence score for a prediction.
        
        Args:
            text: User input string
            
        Returns:
            float: Confidence score (0-1)
        """
        if not text or not text.strip():
            return 0.0
        
        try:
            probabilities = self.pipeline.predict_proba([text.strip().lower()])[0]
            return float(np.max(probabilities))
        except Exception:
            return 0.0
