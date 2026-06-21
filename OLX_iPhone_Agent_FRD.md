# Functional Requirements Document (FRD)
# OLX iPhone Buyer Agent

Version: 1.0
Stack: LangGraph + Playwright + Gemini CLI + FastAPI + Next.js

## Overview
AI agent that searches OLX India iPhone listings, extracts details, analyzes condition, ranks deals, and creates buyer summaries.

## Core Modules

### 1. Search Agent
- Use Playwright browser automation
- Search OLX query: iphone
- Collect listings
- Extract:
  - title
  - price
  - description
  - images
  - location
  - seller details

### 2. Gemini CLI LLM Layer
Responsibilities:
- Extract structured phone data
- Analyze descriptions
- Understand images if supported
- Generate seller questions

Fields:
- model
- storage
- battery health
- repair history
- usage duration
- box
- charger
- bill
- damage indicators

### 3. LangGraph Controller

Workflow:
START
-> Search Node
-> Extraction Node
-> Analysis Node
-> Ranking Node
-> Export Node
-> END

### 4. Ranking Engine

Rule based scoring:
- Battery health
- Price compared to market
- Repair status
- Accessories
- Seller trust signals

### 5. Storage

MVP:
SQLite

Production:
PostgreSQL + pgvector

Tables:
- listings
- phone_analysis
- conversations

### 6. Output

CSV/XLSX dashboard:
- Rank
- Model
- Price
- Battery
- Problems
- Score
- Questions to ask
- URL

### 7. Backend Phase

FastAPI endpoints:
GET /listings
POST /search
POST /analyze

### 8. Frontend Phase

Next.js + shadcn/ui:
- dashboard
- comparison page
- listing details

### 9. Notifications

Integrations:
- WhatsApp API
- Telegram
- Email

### MVP Build Order

1. Playwright OLX extraction
2. Gemini CLI wrapper
3. Data normalization
4. Ranking engine
5. CSV export
6. LangGraph orchestration
7. Dashboard

Goal:
Input:
Find me good iPhones

Output:
Ranked shortlist of best used iPhones with reasoning and questions.
