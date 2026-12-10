#!/usr/bin/env python3
"""
FormTrust Auditor - Synthetic Data Generator
=============================================

Generates labeled synthetic dataset for duplicate and fraud detection training.
Author: Omar
Date: 2026-12-10
"""

import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
import hashlib
import json
from pathlib import Path
import argparse
from tqdm import tqdm


class SyntheticDataGenerator:
    """Generates synthetic form submissions with duplicates and bots."""

    def __init__(self, output_dir="data/synthetic"):
        self.fake = Faker('fr_FR')  # French fake data
        Faker.seed(42)  # Reproducible results
        np.random.seed(42)
        self.fake_domains = ['gmail.com', 'yahoo.fr', 'hotmail.fr', 'orange.fr', 'sfr.fr', 'enetcom.u-sfax.tn']
        self.output_dir = Path(output_dir)

    def _hash_email(self, email):
        """Hash email for RGPD compliance."""
        salt = "FormTrustSecret2026"
        return hashlib.sha256((email + salt).encode()).hexdigest()

    def _generate_legitimate_user(self, dataset_id, is_bot=False):
        """Generate a legitimate user submission."""
        # Base legitimate data
        first_name = self.fake.first_name()
        last_name = self.fake.last_name()
        base_data = {
            'id': f"{dataset_id:004d}",
            'nom': f"{first_name} {last_name}",
            'email': f"{first_name.lower()}.{last_name.lower()}@{random.choice(self.fake_domains)}",
            'telephone': f"+216 {random.choice(['9', '5'])} {random.randint(10000000, 99999999)}",
            'adresse': f"{self.fake.street_address()}, {self.fake.city()} ({self.fake.postcode()})",
            'date': (datetime.now() - timedelta(days=random.randint(0, 30))).strftime('%Y-%m-%d %H:%M:%S'),
            'ip': self.fake.ipv4(),
            'user_agent': self.fake.user_agent(),
            'duree_saisie_s': random.uniform(15.0, 60.0) if not is_bot else random.uniform(2.0, 8.0),
            'message': self.fake.paragraph() if not is_bot else ""
        }
        # Add bot characteristics if needed
        if is_bot:
            base_data['duree_saisie_s'] = random.uniform(2.0, 5.0)  # Very fast (bot)
            base_data['message'] = ""
            base_data['user_agent'] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) [...]"

        return base_data

    def _generate_exact_duplicate(self, original_data, modifications=None):
        """Generate an exact duplicate with optional modifications."""
        duplicate = original_data.copy()
        duplicate['id'] = f"{int(original_data['id']) + 1000:004d}"

        if modifications:
            for key, mod_func in modifications.items():
                if key in duplicate:
                    duplicate[key] = mod_func(original_data[key])

        return duplicate

    def _generate_near_duplicate(self, original_data):
        """Generate a near duplicate with realistic variations."""
        modifications = {
            'nom': lambda x: self.fake.name(),  # Different name
            'email': lambda x: self.fake.ascii_safe_email(),  # Different email
            'telephone': lambda x: self.fake.phone_number(),  # Different phone
        }

        # Some fields remain the same
        for key in ['adresse', 'date', 'duree_saisie_s', 'message']:
            if key in original_data:
                modifications[key] = lambda x: x  # Keep unchanged

        return self._generate_exact_duplicate(original_data, modifications)

    def _generate_bot_submission(self):
        """Generate a bot submission."""
        dataset_id = 1000 + random.randint(0, 9999)
        base = self._generate_legitimate_user(dataset_id, is_bot=True)
        base['message'] = self.fake.paragraph(nb_sentences=1)
        return base

    def _generate_fake_data_user(self, base_data):
        """Generate fake user data (invalid data)."""
        fake_data = base_data.copy()
        fake_data['telehone'] = self.fake.email()  # Wrong field
        fake_data['message'] = "Lorem ipsum dolor sit amet, consectetur adipiscing elit."
        fake_data['duree_saisie_s'] = random.uniform(10.0, 30.0)
        return fake_data

    def generate_dataset(self, n_intact=50, n_duplicates_near=10, n_bots=5,
                        n_fake_data=5, output_file="data/synthetic/synthetic_dataset.csv"):
        """
        Generate complete synthetic dataset.

        Args:
            n_intact: Number of intact legitimate submissions
            n_duplicates_near: Number of near-duplicates
            n_bots: Number of bot submissions
            n_fake_data: Number of fake data submissions
            output_file: Output CSV file path
        """
        # Add progress bar
        total_users = n_intact + n_duplicates_near + n_bots + n_fake_data
        print(f"Generating {total_users} synthetic submissions...")

        all_data = []

        # Step 1: Generate base legitimate users
        print("1. Generating legitimate users...")
        for i in range(n_intact):
            user = self._generate_legitimate_user(i+1)
            user['label'] = 'legitimate'
            all_data.append(user)

        # Step 2: Generate near-duplicates
        print("2. Generating near-duplicates...")
        duplicate_count = 0
        for i in range(n_intact):
            if duplicate_count >= n_duplicates_near:
                break

            original = self._generate_legitimate_user(i+1)
            near_dup = self._generate_near_duplicate(original)
            near_dup['label'] = 'duplicate'
            all_data.append(near_dup)
            duplicate_count += 1

        # Step 3: Generate bots
        print("3. Generating bot submissions...")
        for i in range(n_bots):
            bot = self._generate_bot_submission()
            bot['label'] = 'bot'
            all_data.append(bot)

        # Step 4: Generate fake data
        print("4. Generating fake data entries...")
        for i in range(min(n_intact, n_fake_data)):
            # Give fake records unique IDs; reusing legitimate IDs would let
            # the same submission appear in multiple target classes/splits.
            base = self._generate_legitimate_user(2000 + i)
            fake = self._generate_fake_data_user(base)
            fake['label'] = 'fake_data'
            all_data.append(fake)

        # Convert to DataFrame
        df = pd.DataFrame(all_data)

        # Create summary statistics
        print("\n=== Dataset Summary ===")
        print(df['label'].value_counts())
        print(f"\nTotal submissions: {len(df)}")

        # Save to CSV
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"\n[OK] Dataset saved to: {output_path}")

        # Save list of IDs with duplicates (for LightGBM)
        duplicate_ids = df[df['label'] == 'duplicate']['id'].tolist()
        json_path = output_path.parent / 'duplicate_ids.json'
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(unique(duplicate_ids), f, indent=2)
        print(f"[OK] Duplicate IDs list saved to: {json_path}")

        return df

    def generate_sample_dataset(self, output_file="data/synthetic/sample_50.csv"):
        """Generate the 50-line example dataset (shared with team)."""
        print("Generating 50-line example dataset...")

        all_data = []

        # Generate 40 legitimate users
        for i in range(40):
            user = self._generate_legitimate_user(i+1)
            user['label'] = 'legitimate'
            all_data.append(user)

        # Generate 5 near-duplicates
        for i in range(5):
            base = self._generate_legitimate_user(i*5 + 1)
            dup = self._generate_near_duplicate(base)
            dup['label'] = 'duplicate'
            all_data.append(dup)

        # Generate 5 bots
        for i in range(5):
            bot = self._generate_bot_submission()
            bot['label'] = 'bot'
            all_data.append(bot)

        df = pd.DataFrame(all_data)

        # Save
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"[OK] Sample dataset saved to: {output_path}")
        print(f"\nSample output JSON:")
        print(df.head(2).to_json(orient='records', indent=2))

        return df


def unique(seq):
    """Remove duplicates from list while preserving order."""
    seen = set()
    result = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def check_script():
    """Run test generation to verify script works."""
    print("Testing data generator...")
    try:
        gen = SyntheticDataGenerator()
        df_sample = gen.generate_sample_dataset("data/synthetic/test_sample.csv")
        print(f"\n[OK] Test successful! Generated {len(df_sample)} rows")
        print(f"Labels: {df_sample['label'].value_counts().to_dict()}")
        return True
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate synthetic data for FormTrust Auditor')
    parser.add_argument('--sample-only', action='store_true', help='Generate only 50-line sample')
    parser.add_argument('--complete', action='store_true', help='Generate complete dataset')
    parser.add_argument('--n-intact', type=int, default=400, help='Number of intact users')
    parser.add_argument('--n-duplicates', type=int, default=80, help='Number of near-duplicates')
    parser.add_argument('--n-bots', type=int, default=40, help='Number of bot submissions')
    parser.add_argument('--n-fake-data', type=int, default=40, help='Number of fake-data submissions')
    parser.add_argument('--output-dir', type=str, default='data/synthetic', help='Output directory')
    args = parser.parse_args()

    generator = SyntheticDataGenerator(output_dir=args.output_dir)

    if args.sample_only:
        generator.generate_sample_dataset()
    else:
        generator.generate_dataset(
            n_intact=args.n_intact,
            n_duplicates_near=args.n_duplicates,
            n_bots=args.n_bots,
            n_fake_data=args.n_fake_data,
            output_file=f"{args.output_dir}/synthetic_dataset.csv"
        )
