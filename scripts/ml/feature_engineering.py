#!/usr/bin/env python3
"""
FormTrust Auditor - Feature Engineering Script
==============================================

Extracts features from form submissions for ML model training.
Features include:
- Identity similarity features (name/email/phone matching)
- Validity features (domain, phone format, postcode)
- Text features (entropy, repeated characters, language)
- Behavioral features (fill time, IP frequency, user-agent)

Author: Omar
Date: 2026-12-10
"""

import pandas as pd
import numpy as np
from datetime import datetime
import re
import json
from pathlib import Path
from collections import Counter, defaultdict
import argparse
from tqdm import tqdm
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/feature_engineering.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """Extract features from form submissions."""

    def __init__(self, df, duplicate_ids_path=None):
        """
        Initialize feature extractor.

        Args:
            df: DataFrame containing form submissions
            duplicate_ids_path: Path to JSON file with duplicate IDs
        """
        self.df = df.copy()
        self.duplicate_ids = set()
        self.duplicate_clusters = defaultdict(list)

        if duplicate_ids_path:
            with open(duplicate_ids_path, 'r', encoding='utf-8') as f:
                self.duplicate_ids = {str(value) for value in json.load(f)}

        logger.info(f"Loaded dataset with {len(df)} submissions")
        logger.info(f"Found {len(self.duplicate_ids)} duplicate IDs")

    def _normalize_text(self, text):
        """Normalize text (lowercase, strip whitespace, remove extra spaces)."""
        if pd.isna(text):
            return ""
        return str(text).lower().strip()

    def _clean_email(self, email):
        """Clean email for validation."""
        if pd.isna(email):
            return None
        email = str(email).lower().strip()
        return email

    def _clean_phone(self, phone):
        """Clean phone number (keep digits only)."""
        if pd.isna(phone):
            return None
        phone = re.sub(r'\D', '', str(phone))
        return phone if phone else None

    def _is_junk_email(self, email):
        """Check if email appears to be junk/temporary."""
        if not email or pd.isna(email):
            return True

        junk_domains = ['temporaryinbox.com', 'guerrillamail.com',
                       '10minutemail.com', 'trashmail.com',
                       'tempmail.com', 'yopmail.com']

        return any(domain in self._normalize_text(email) for domain in junk_domains)

    def _extract_first_name_last_name(self, name):
        """Extract first and last name from full name."""
        if pd.isna(name):
            return None, None

        name = self._normalize_text(name)
        parts = [p for p in name.split() if p]

        if len(parts) >= 2:
            return parts[0], parts[-1]
        elif len(parts) == 1:
            return parts[0], None
        else:
            return None, None

    def _compute_entropy(self, text):
        """Compute Shannon entropy of text."""
        if not text or pd.isna(text):
            return 0.0

        text = text.lower()
        if len(text) == 0:
            return 0.0

        # Count character frequencies
        counter = Counter(text)
        total = len(text)

        # Calculate entropy
        entropy = 0.0
        for count in counter.values():
            p = count / total
            entropy -= p * np.log2(p)

        return entropy

    def _compute_repeated_char_ratio(self, text):
        """Compute ratio of repeated characters."""
        if not text or pd.isna(text):
            return 0.0

        text = str(text)
        total_chars = len(text)
        repeats = sum(1 for char in text if text.count(char) > 1)

        return repeats / total_chars if total_chars > 0 else 0.0

    def _validate_phone_format(self, phone):
        """Validate phone number (French format)."""
        if not phone or pd.isna(phone):
            return False
        # French phone numbers: 10 digits after country code (+33 or 06/07)
        phone_clean = re.sub(r'\D', '', str(phone))
        return len(phone_clean) >= 10

    def _validate_email_format(self, email):
        """Validate email format."""
        if not email or pd.isna(email):
            return False
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def _extract_domain(self, email):
        """Extract domain from email."""
        if not email or pd.isna(email):
            return None
        email = self._clean_email(email)
        if '@' in email:
            return email.split('@')[1]
        return None

    def _extract邮政编码(self, adresse):
        """Extract postcode from address in French."""
        if pd.isna(adresse):
            return None
        # French postcode pattern: 5 digits
        match = re.search(r'\b[0-9]{5}\b', str(adresse))
        return int(match.group()) if match else None

    def _normalize邮政编码_Ville(self, postcode, adresse):
        """Normalize postcode-city pair."""
        if pd.isna(adresse):
            return None

        adresse = str(adresse).lower()
        postcode = str(postcode) if pd.notna(postcode) else ""

        # Extract city name from address
        city_match = re.search(r'(paris|lyon|marseille|nice|bordeaux|toulouse|strasbourg|nantes|rennes|montpellier|le mans|besançon|grenoble|dijon|angers|orléans|rouen|le havre|reims|amiens|brest|nancy|caen|tours|nemours|chambéry|vanves|templerey|chapman)', adresse)
        city = city_match.group(1) if city_match else None

        return f"{postcode}_{city}" if postcode else None

    def _compute_fill_time_bins(self, seconds):
        """Bin fill time into categories."""
        if pd.isna(seconds):
            return 'unknown'
        if seconds < 3:
            return '< 3s (very fast)'
        elif seconds < 10:
            return '< 10s (fast)'
        elif seconds < 30:
            return '< 30s (normal)'
        else:
            return '> 30s (slow)'

    def extract_features(self, duplicate_ids_path=None, output_file=None):
        """
        Extract and compute all features.

        Args:
            duplicate_ids_path: Path to duplicate IDs JSON file
            output_file: Path to save features (or None for preview)
        """
        if duplicate_ids_path:
            with open(duplicate_ids_path, 'r', encoding='utf-8') as f:
                self.duplicate_ids = {str(value) for value in json.load(f)}

        logger.info("Starting feature extraction...")

        # Step 1: Preprocessing
        logger.info("1. Normalizing text fields...")
        self.df['nom_norm'] = self.df['nom'].apply(self._normalize_text)
        self.df['email_norm'] = self.df['email'].apply(self._clean_email)
        self.df['adresse_norm'] = self.df['adresse'].apply(self._normalize_text)
        self.df['message_norm'] = self.df['message'].apply(self._normalize_text)
        self.df['telephone_norm'] = self.df['telephone'].apply(self._clean_phone)

        # Step 2: Extract structured data
        logger.info("2. Extracting structured information...")
        self.df['first_name'] = self.df['nom_norm'].apply(lambda x: x.split()[0][0] if x and len(x.split()) > 0 else '')
        self.df['last_name'] = self.df['nom_norm'].apply(lambda x: x.split()[-1] if x and len(x.split()) > 0 else '')

        self.df['email_domain'] = self.df['email_norm'].apply(self._extract_domain)
        self.df['postcode'] = self.df['adresse'].apply(self._extract邮政编码)
        self.df['postcode_city_norm'] = self.df.apply(
            lambda row: self._normalize邮政编码_Ville(row['postcode'], row['adresse_norm']),
            axis=1
        )

        self.df['fill_time_bin'] = self.df['duree_saisie_s'].apply(self._compute_fill_time_bins)

        # Step 3: Compute features
        logger.info("3. Computing text features...")
        text_features = {
            'entropy_nom': self.df['nom_norm'].apply(self._compute_entropy),
            'entropy_email': self.df['email_norm'].apply(self._compute_entropy),
            'entropy_message': self.df['message_norm'].apply(self._compute_entropy),
            'repeated_chars_nom': self.df['nom_norm'].apply(self._compute_repeated_char_ratio),
            'repeated_chars_email': self.df['email_norm'].apply(self._compute_repeated_char_ratio),
            'repeated_chars_message': self.df['message_norm'].apply(self._compute_repeated_char_ratio)
        }

        # Step 4: Compute validity features
        logger.info("4. Computing validity features...")
        validity_features = {
            'email_valid_format': self.df['email_norm'].apply(self._validate_email_format),
            'email_junk': self.df['email_norm'].apply(self._is_junk_email),
            'phone_valid_format': self.df['telephone_norm'].apply(self._validate_phone_format),
            'postcode_valid': self.df['postcode'].apply(lambda x: int(x) >= 10000 if pd.notna(x) else False)
        }

        # Step 5: Compute duplication features
        logger.info("5. Computing duplication features...")

        # Calculate duplicate count per user (including current ID)
        duplicate_counts = Counter()
        for idx, row in self.df.iterrows():
            row_id = row['id']
            row_email = row['email_norm']
            row_postcode = row['postcode']

            # Count duplicates by exact email match
            email_matches = (self.df['email_norm'] == row_email).sum()
            duplicate_counts[row_id] += email_matches - 1  # Exclude self

            # Count duplicates by postcode match
            if pd.notna(row_postcode):
                postcode_matches = (self.df['postcode'] == row_postcode).sum()
                duplicate_counts[row_id] += postcode_matches - 1

        # Calculate similarity scores
        duplicate_features = {
            'duplicate_count_email': [duplicate_counts[mid] for mid in self.df['id']],
            'duplicate_count_total': [duplicate_counts[mid] for mid in self.df['id']],
            'is_duplicate': [1 if mid in self.duplicate_ids else 0 for mid in self.df['id']]
        }

        # Step 5: Compute duplication features (calculate from full dataset)
        logger.info("5. Computing duplication features...")

        # Calculate True duplicate counts from the DataFrame
        @staticmethod
        def _compute_email_domain_count(current_id, current_email, dataframe):
            """Compute count of entries with the same email domain."""
            if pd.isna(current_email):
                return 0
            email_domain = current_email.split('@')[1]
            return (df['email_norm'].str.split('@').str[1] == email_domain).sum()

        # Compute all metrics directly from DataFrame
        total_len = len(self.df)
        duplicate_data = []

        for idx, row in tqdm(self.df.iterrows(), total=len(self.df), desc="Joining data"):
            # Compute email domain count (count same domain in dataset)
            current_email = row['email_norm']
            email_domain_count = 0
            if pd.notna(current_email) and '@' in current_email:
                email_domain = current_email.split('@')[1]
                email_domain_count = (self.df['email_norm'].str.split('@').str[1] == email_domain).sum()

            # Compute postcode match ratio (same postcode)
            current_postcode = row['postcode']
            postcode_match_ratio = 0.0
            if pd.notna(current_postcode):
                postcode_match_ratio = (self.df['postcode'] == current_postcode).sum() / total_len

            duplicate_data.append({
                'email_domain_count': email_domain_count,
                'postcode_match_ratio': postcode_match_ratio
            })

        duplicate_features = pd.DataFrame(duplicate_data)

        # Merge with other features
        self.df = pd.concat([
            self.df, duplicate_features
        ], axis=1)

        # Step 6: Preserve the original multiclass label.
        # The trainer encodes these names for LightGBM, but keeping them here
        # makes the feature matrix self-describing and supports explanations.
        logger.info("6. Preserving multiclass labels...")
        allowed_labels = {'legitimate', 'duplicate', 'bot', 'fake_data'}
        unknown_labels = set(self.df['label'].dropna().astype(str)) - allowed_labels
        if unknown_labels:
            raise ValueError(f"Unknown labels: {sorted(unknown_labels)}")
        self.df['label'] = self.df['label'].astype(str)

        # Step 7: Combine all features
        logger.info("7. Combining all features...")

        # Self-contained feature dictionary for each row (without cross-feature matching)
        # This ensures features can be computed on new data without accessing the full dataset
        feature_dict = {
            # Duplicate features computed against the complete input dataset.
            'email_domain_count': duplicate_features['email_domain_count'],
            'postcode_match_ratio': duplicate_features['postcode_match_ratio'],
            'duplicate_count_email': [duplicate_counts[mid] for mid in self.df['id']],
            'duplicate_count_total': [duplicate_counts[mid] for mid in self.df['id']],
            # Do not include is_duplicate: it is derived from the target-side
            # duplicate_ids file and would leak the answer into the model.
            # Preserve the source identifier for prediction output and auditing.
            'id': self.df['id'].astype(str),

            # Validity features
            'email_valid_format': validity_features['email_valid_format'],
            'email_junk': validity_features['email_junk'],
            'phone_valid_format': validity_features['phone_valid_format'],
            'postcode_valid': validity_features['postcode_valid'],

            # Text features
            'entropy_nom': text_features['entropy_nom'],
            'entropy_email': text_features['entropy_email'],
            'entropy_message': text_features['entropy_message'],
            'repeated_chars_nom': text_features['repeated_chars_nom'],
            'repeated_chars_email': text_features['repeated_chars_email'],
            'repeated_chars_message': text_features['repeated_chars_message'],

            # Behavioral features
            'fill_time_fast': self.df['duree_saisie_s'].apply(lambda s: 1 if s < 3 else 0),
            'fill_time_very_fast': self.df['duree_saisie_s'].apply(lambda s: 1 if s < 5 else 0),

            # Name features
            'first_name_length': self.df['first_name'].str.len(),

            # Target
            'label': self.df['label']
        }

        # Create feature DataFrame
        feature_df = pd.DataFrame(feature_dict)

        # Drop rows with NaN values (rare, but could occur)
        feature_df = feature_df.dropna()

        logger.info(f"Features extracted for {len(feature_df)} submissions")
        logger.info(f"\nFeature columns: {list(feature_df.columns)}")

        # Save features
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            feature_df.to_csv(output_path, index=False, encoding='utf-8-sig')
            logger.info(f"[OK] Features saved to: {output_path}")
        else:
            logger.info("\n\n=== Preview of Features ===")
            logger.info(feature_df.head(10).to_string())

        return feature_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Extract features from form submissions')
    parser.add_argument('--input', type=str, required=True, help='Input CSV file')
    parser.add_argument('--output', type=str, default='data/synthetic/feature_matrix.csv', help='Output CSV file')
    parser.add_argument('--duplicate-ids', type=str, help='Path to duplicate IDs JSON file')
    parser.add_argument('--preview', action='store_true', help='Show preview only')
    args = parser.parse_args()

    # Load data
    df = pd.read_csv(args.input, encoding='utf-8-sig')
    logger.info(f"Loaded training data: {df.shape}")

    # Extract features
    reducer = FeatureExtractor(df, duplicate_ids_path=args.duplicate_ids)
    features = reducer.extract_features(
        duplicate_ids_path=args.duplicate_ids,
        output_file=args.output if not args.preview else None
    )

    # Calculate and report feature statistics
    logger.info("\n\n=== Feature Statistics ===")
    for col in features.columns:
        if col not in {'label', 'id'} and pd.api.types.is_numeric_dtype(features[col]):
            logger.info(f"{col}: mean={features[col].mean():.4f}, std={features[col].std():.4f}, min={features[col].min():.4f}, max={features[col].max():.4f}")

    logger.info(f"\nLabel distribution: {features['label'].value_counts().to_dict()}")
