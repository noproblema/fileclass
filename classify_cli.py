#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
classify_cli.py - Non-Interactive CLI Utility for File Classification

This script serves as the command-line interface for the AdvancedFileClassifier 
engine. It maps all classification, analytics, and export functionalities to 
standard argparse parameters, outputting strictly to stdout/stderr.

Usage:
    python classify_cli.py /path/to/scan --json report.json
    python classify_cli.py /path/to/scan --interactive

Metadata:
    Author:      noproblema
    Email:       noproblema@geocities.com
    Version:     3.0.0
    License:     MIT
    Date:        2026-06-24
"""

# Copyright (c) 2026 noproblema. All rights reserved.
# SPDX-License-Identifier: MIT

import argparse
import sys
import os
from file_classifier import AdvancedFileClassifier

def run_interactive(classifier):
    """Launches the legacy interactive menu."""
    while True:
        print("\n" + "="*35)
        print("  ADVANCED FILE CLASSIFIER MENU  ")
        print("="*35)
        print("1. Scan Another Directory")
        print("2. Show Full Hierarchy")
        print("3. Show Largest Files")
        print("4. Show Detailed Statistics")
        print("5. Export to JSON")
        print("6. Export to CSV")
        print("7. Exit")
        
        choice = input("\nSelect an option (1-7): ").strip()
        if choice == '1':
            path = input("Enter directory path: ").strip() or "."
            follow = input("Follow symlinks? (y/n): ").strip().lower() == 'y'
            hidden = input("Ignore hidden? (y/n): ").strip().lower() == 'y'
            classifier.scan(path, follow_symlinks=follow, ignore_hidden=hidden)
            
            # Show the basic summary immediately after scanning, like the original script
            classifier.print_basic_summary()
            
        elif choice == '2': classifier.show_full_hierarchy()
        elif choice == '3':
            n = input("How many top files? (Default 10): ").strip()
            classifier.show_largest_files(int(n) if n.isdigit() else 10)
        elif choice == '4': classifier.show_detailed_statistics()
        elif choice == '5': classifier.export_to_json()
        elif choice == '6': classifier.export_to_csv()
        elif choice == '7': break

def main():
    parser = argparse.ArgumentParser(description="Non-interactive Advanced File Classifier")
    parser.add_argument('directory', nargs='?', default='.', help='Directory path to scan')
    parser.add_argument('-c', '--config', type=str, help='Path to custom JSON config')
    parser.add_argument('--no-scan-hidden', action='store_true', help='Ignore hidden files/dirs')
    parser.add_argument('--follow-symlinks', action='store_true', help='Follow symbolic links')
    
    # Map menu options to parameters
    parser.add_argument('--summary', action='store_true', help='Show basic summary instead of hierarchy')
    parser.add_argument('--hierarchy', action='store_true', help='Show full hierarchy (Default Output)')
    parser.add_argument('--largest', nargs='?', const=10, type=int, metavar='N', help='Show top N largest files')
    parser.add_argument('--stats', action='store_true', help='Show detailed statistics')
    parser.add_argument('--json', nargs='?', const='__default__', type=str, metavar='FILE', help='Export to JSON')
    parser.add_argument('--csv', nargs='?', const='__default__', type=str, metavar='FILE', help='Export to CSV')
    
    # Interactive mode override
    parser.add_argument('-i', '--interactive', action='store_true', help='Run in interactive mode')

    args = parser.parse_args()
    
    classifier = AdvancedFileClassifier()
    if args.config:
        classifier.load_config(args.config)
    elif os.path.exists('config.json'):
        classifier.load_config('config.json')

    # Execute scan
    classifier.scan(args.directory, follow_symlinks=args.follow_symlinks, ignore_hidden=args.no_scan_hidden)
    
    # Determine if any specific action was requested
    has_action = any([args.summary, args.hierarchy, args.largest is not None, args.stats, args.json is not None, args.csv is not None])
    
    # Default behavior: if no actions and not interactive, print FULL HIERARCHY
    if not has_action and not args.interactive:
        classifier.show_full_hierarchy()

    # Execute requested actions (if any flags were passed alongside interactive mode)
    if args.summary: classifier.print_basic_summary()
    if args.hierarchy: classifier.show_full_hierarchy()
    if args.largest is not None: classifier.show_largest_files(args.largest)
    if args.stats: classifier.show_detailed_statistics()
    if args.json is not None:
        filename = None if args.json == '__default__' else args.json
        classifier.export_to_json(filename)
    if args.csv is not None:
        filename = None if args.csv == '__default__' else args.csv
        classifier.export_to_csv(filename)
        
    # Launch interactive mode if requested
    if args.interactive:
        # Show the basic summary immediately after the initial scan before showing the menu
        classifier.print_basic_summary()
        run_interactive(classifier)

if __name__ == "__main__":
    main()
