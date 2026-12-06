# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-12-06

### Added

- Quality checks for complete per-year dataset coverage, contract date anomalies and allocation-to-contract link coverage.

### Fixed

- Publish the database and attachment catalogues together with rollback on failure.
- Generate inventory and quality notes from the current database instead of snapshot-specific constants.
- Document that allocation `CONTID` values are not guaranteed foreign keys.
- Execute notebooks successfully when the configured temporary IPC path is too long.

## [0.1.0] - 2026-12-04

### Added

- Reproducible collection of Armenia's e-gov interactive budget pages and XML datasets, with source manifests and checksums.
- Normalized DuckDB database schema, trilingual views, raw source rows and quality checks.
- Persistent Armenian, English and Russian translation catalogue with manual terminology overrides.
- Bounded, resumable downloader for procurement attachments with download state and file hashes.
- English, Armenian and Russian documentation, data dictionary and executable example notebooks.
