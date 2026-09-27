# SPOT V4 Major-Mover Early Detector V1

Date: 2026-09-28
Status: research/shadow implementation
Decision authority: NONE
Execution effect: NONE

## Purpose

Add a dedicated Major-Mover precursor layer between Micro Sonar and bounded Fast Qualification so LSK/ONE/QNT-class moves can be surfaced earlier without turning Hyper criteria into a gate for ordinary +10%, +20% or +30% Spot moves.

## Pipeline

Micro Observer -> Unified Attention Sonar -> Major-Mover Precursor V1 -> Sonar Fast Qualification -> research Entry Decision / Forward Validation

Major-Mover states: NONE, PRE_HYPER_WATCH, HYPER_ARMED, IGNITION_READY, IGNITION_ACTIVE.

The precursor layer is additive. It can increase qualification priority but does not alter qualification status, Canonical READY, Paper, Telegram, BE or live-order authority.

Sonar Fast Qualification output schema moves from 1.1.0 to 1.2.0 to expose optional Major-Mover context while preserving existing status semantics.

## Evidence families

The classifier can consume structure/breakout-hold context, price/rank velocity, Micro persistence, RS vs BTC, OI reservoir (1H/8H/24H/since-base when available), funding/positioning asymmetry, immediate flow, trigger proximity, catalyst freshness, room to supply and base/re-accumulation metadata.

Unavailable optional futures/catalyst inputs stay explicit UNAVAILABLE. They are never synthesized and never reject a normal Spot candidate.

## Non-blocking contract

- major_mover_required_for_normal_ready = false
- missing derivatives = FAIL_OPEN
- missing catalyst = FAIL_OPEN
- Major-Mover state cannot reduce the normal Sonar/Fast-Qualification score
- Major-Mover state cannot change an existing qualification result
- ordinary +10/+20/+30% candidates keep the existing path
- precursor failure cannot stop Fast Qualification
- no Canonical READY / Paper / Telegram / BE / live-order mutation

## Fixture intent

LSK: reservoir -> breakout -> squeeze / OI unwind. ONE: negative-funding / positioning asymmetry -> reclaim -> acceleration. QNT: HTF breakout + catalyst + OI expansion -> acceleration.

These fixtures define evidence families, not universal hard thresholds. Forward validation and negative controls remain required before future promotion.

## Runtime cost

The precursor sidecar adds no global Binance scan. It consumes existing Sonar/Micro artifacts and an optional local context artifact. Fast Qualification remains bounded to its existing symbol cap.

## Validation

Regression covers missing futures/catalyst fail-open behavior, ONE-style HYPER_ARMED, QNT-style IGNITION_ACTIVE, retention of NONE rows, identical Fast-Qualification outcome with/without Major-Mover enrichment, and minute-sidecar ordering Micro -> Major-Mover -> Fast Qualification.