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
import os
import sys

from file_classifier import AdvancedFileClassifier, ConfigError

# Sentinel used by nargs='?' flags to mean "export using the default filename".
_DEFAULT_OUTPUT = '__default__'

MENU_ITEMS = [
    ('1', 'Scan Another Directory'),
    ('2', 'Show Full Hierarchy'),
    ('3', 'Show Largest Files'),
    ('4', 'Show Detailed Statistics'),
    ('5', 'Export to JSON'),
    ('6', 'Export to CSV'),
    ('7', 'Exit'),
]


def _ask_yes_no(question):
    """Prompts until the user answers y/n and returns a boolean."""
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ('y', 'n'):
            return answer == 'y'
        print("Please answer 'y' or 'n'.")


def _rescan(classifier):
    """Interactive helper: collects scan options and rescans a directory."""
    path = input("Enter directory path: ").strip() or "."
    follow = _ask_yes_no("Follow symlinks?")
    hidden = _ask_yes_no("Ignore hidden?")
    classifier.scan(path, follow_symlinks=follow, ignore_hidden=hidden)
    # Show the basic summary immediately after scanning, like the original script
    classifier.print_basic_summary()


def run_interactive(classifier):
    """Launches the legacy interactive menu."""
    actions = {
        '1': lambda: _rescan(classifier),
        '2': classifier.show_full_hierarchy,
        '3': _prompt_largest_files,
        '4': classifier.show_detailed_statistics,
        '5': classifier.export_to_json,
        '6': classifier.export_to_csv,
    }
    while True:
        width = 35
        print("\n" + "=" * width)
        print("  ADVANCED FILE CLASSIFIER MENU  ")
        print("=" * width)
        for key, label in MENU_ITEMS:
            print(f"{key}. {label}")

        choice = input("\nSelect an option (1-7): ").strip()
        if choice == '7':
            break
        action = actions.get(choice)
        if action is not None:
            action()
        else:
            print("Invalid option, please choose 1-7.")


def _prompt_largest_files(classifier):
    """Interactive helper: asks for N and shows the top N largest files."""
    n = input("How many top files? (Default 10): ").strip()
    classifier.show_largest_files(int(n) if n.isdigit() else 10)


def build_parser():
    """Constructs the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Non-interactive Advanced File Classifier")
    parser.add_argument('directory', nargs='?', default='.',
                        help='Directory path to scan')
    parser.add_argument('-c', '--config', type=str,
                        help='Path to custom JSON config')
    parser.add_argument('--no-scan-hidden', action='store_true',
                        help='Ignore hidden files/dirs')
    parser.add_argument('--follow-symlinks', action='store_true',
                        help='Follow symbolic links')

    # Map menu options to parameters
    parser.add_argument('--summary', action='store_true',
                        help='Show basic summary instead of hierarchy')
    parser.add_argument('--hierarchy', action='store_true',
                        help='Show full hierarchy (Default Output)')
    parser.add_argument('--largest', nargs='?', const=10, type=int, metavar='N',
                        help='Show top N largest files')
    parser.add_argument('--stats', action='store_true',
                        help='Show detailed statistics')
    parser.add_argument('--json', nargs='?', const=_DEFAULT_OUTPUT, type=str,
                        metavar='FILE', help='Export to JSON')
    parser.add_argument('--csv', nargs='?', const=_DEFAULT_OUTPUT, type=str,
                        metavar='FILE', help='Export to CSV')

    # Interactive mode override
    parser.add_argument('-i', '--interactive', action='store_true',
                        help='Run in interactive mode')
    return parser


def _load_classifier(args):
    """Creates the classifier and loads config, exiting cleanly on errors."""
    classifier = AdvancedFileClassifier()
    config_path = args.config or (
        'config.json' if os.path.exists('config.json') else None)
    if config_path:
        try:
            classifier.load_config(config_path)
        except ConfigError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
    return classifier


def _run_requested_actions(classifier, args):
    """Executes the reporting/export flags explicitly requested by the user."""
    if args.summary:
        classifier.print_basic_summary()
    if args.hierarchy:
        classifier.show_full_hierarchy()
    if args.largest is not None:
        classifier.show_largest_files(args.largest)
    if args.stats:
        classifier.show_detailed_statistics()
    if args.json is not None:
        filename = None if args.json == _DEFAULT_OUTPUT else args.json
        classifier.export_to_json(filename)
    if args.csv is not None:
        filename = None if args.csv == _DEFAULT_OUTPUT else args.csv
        classifier.export_to_csv(filename)


def main():
    parser = build_parser()
    args = parser.parse_args()

    classifier = _load_classifier(args)

    # Execute scan
    try:
        classifier.scan(args.directory, follow_symlinks=args.follow_symlinks,
                        ignore_hidden=args.no_scan_hidden)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    # Determine if any specific action was requested
    has_action = any([
        args.summary, args.hierarchy, args.largest is not None,
        args.stats, args.json is not None, args.csv is not None,
    ])

    # Default behavior: if no actions and not interactive, print FULL HIERARCHY
    if not has_action and not args.interactive:
        classifier.show_full_hierarchy()

    _run_requested_actions(classifier, args)

    # Launch interactive mode if requested
    if args.interactive:
        # Show the basic summary immediately after the initial scan
        # before presenting the menu
        classifier.print_basic_summary()
        run_interactive(classifier)


if __name__ == "__main__":
    main()
