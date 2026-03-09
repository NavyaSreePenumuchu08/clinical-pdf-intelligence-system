# Multi-Agent Clinical PDF Intelligence System

This project implements a multi-agent AI system for analyzing clinical PDF documents.

The system extracts structured information such as:

- Sample sizes
- Medical entities
- Clinical outcomes
- Safety information
- Structured summaries

## Architecture

The system uses a multi-agent architecture built with CrewAI.

Pipeline:

PDF → Text Extraction → Chunking → Multi-Agent Analysis → Verification → HTML Report

Agents:

- OCR & Document Structuring Agent
- Medical NER Agent
- Evidence Extraction Agent
- Summary Agent
- Safety Validation Agent

## Technologies Used

- Python
- CrewAI
- OpenAI API
- Streamlit
- OCR / PDF Extraction

## How to Run

Install dependencies:
pip install -r requirements.txt

Run the backend:
python src/main.py

Run the frontend:
streamlit run app.py


## Author

Navya Sree Penumuchu  
M.Sc Applied Computer Science  
SRH Hochschule Heidelberg