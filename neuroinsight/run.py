#!/usr/bin/env python
"""
NeuroInsight - ASD Assessment System - Main Runner

Usage:
    python run.py --setup          # Create directories
    python run.py --generate-data  # Generate synthetic CSV datasets
    python run.py --train          # Train all ML models
    python run.py --evaluate       # Evaluate trained models on test set
    python run.py --serve          # Start Flask web server
    python run.py --test           # Run unit test suite
    python run.py --all            # Run full pipeline (data + train + evaluate)
    python run.py                  # Default: start server
"""
import argparse
import os
import sys

# Ensure project root on path
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def setup():
    """Create necessary directories."""
    dirs = [
        'data',
        'models',
        'reports',
        os.path.join('ml', 'plots'),
    ]
    for d in dirs:
        full_path = os.path.join(_ROOT, d)
        os.makedirs(full_path, exist_ok=True)
    print("Directory setup complete.")


def generate_data():
    from src.data_generator import generate_and_save_datasets
    print("=" * 50)
    print("Generating synthetic ASD datasets...")
    print("=" * 50)
    train_df, test_df = generate_and_save_datasets()
    print(f"\nDataset summary:")
    print(f"  Train: {train_df.shape[0]} rows × {train_df.shape[1]} cols")
    print(f"  Test:  {test_df.shape[0]} rows × {test_df.shape[1]} cols")
    print("\nDone. Files saved:")
    print(f"  {os.path.join(_ROOT, 'data', 'train.csv')}")
    print(f"  {os.path.join(_ROOT, 'data', 'test.csv')}")


def train():
    from ml.train_models import train_all_models
    print("=" * 50)
    print("Training all ML models...")
    print("=" * 50)
    results = train_all_models()
    print("\nTraining complete. Models saved to:", os.path.join(_ROOT, 'models'))
    return results


def evaluate():
    from ml.evaluate import run_full_evaluation
    print("=" * 50)
    print("Running full model evaluation...")
    print("=" * 50)
    results = run_full_evaluation()
    print("\nEvaluation complete. Plots saved to:", os.path.join(_ROOT, 'ml', 'plots'))
    return results


def run_app():
    from backend.app import app
    print("=" * 50)
    print("Starting NeuroInsight server...")
    print("URL: http://localhost:5000")
    print("Press Ctrl+C to stop.")
    print("=" * 50)
    app.run(debug=True, port=5000, host='0.0.0.0')


def run_tests():
    import unittest
    print("=" * 50)
    print("Running NeuroInsight test suite...")
    print("=" * 50)
    loader = unittest.TestLoader()
    tests_dir = os.path.join(_ROOT, 'tests')
    suite = loader.discover(tests_dir, pattern='test_*.py')
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='NeuroInsight — ASD Assessment System Runner',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--setup',         action='store_true', help='Create project directories')
    parser.add_argument('--generate-data', action='store_true', help='Generate synthetic datasets')
    parser.add_argument('--train',         action='store_true', help='Train all ML models')
    parser.add_argument('--evaluate',      action='store_true', help='Evaluate models on test set')
    parser.add_argument('--serve',         action='store_true', help='Start Flask web server')
    parser.add_argument('--test',          action='store_true', help='Run unit test suite')
    parser.add_argument('--all',           action='store_true', help='Run full pipeline')

    args = parser.parse_args()
    setup()

    ran_something = False

    if args.all or args.generate_data:
        generate_data()
        ran_something = True

    if args.all or args.train:
        train()
        ran_something = True

    if args.all or args.evaluate:
        evaluate()
        ran_something = True

    if args.serve:
        run_app()
        ran_something = True

    if args.test:
        success = run_tests()
        sys.exit(0 if success else 1)
        ran_something = True

    if not ran_something:
        # Default: start the web server
        run_app()
