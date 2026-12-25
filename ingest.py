import argparse
from pathlib import Path
from app.knowledge import ingest_pdf

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Index a medical PDF locally')
    parser.add_argument('--pdf',required=True,type=Path)
    p=parser.parse_args().pdf
    print(ingest_pdf(p.read_bytes(),p.name))
