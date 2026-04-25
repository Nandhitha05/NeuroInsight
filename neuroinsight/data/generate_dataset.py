"""
NeuroInsight - Standalone Dataset Generation Script
Run this file directly to regenerate data/train.csv and data/test.csv
"""
import os
import sys

# Ensure project root on path
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from src.data_generator import generate_and_save_datasets

if __name__ == '__main__':
    generate_and_save_datasets()
    print("Dataset generation complete.")
