#!/usr/bin/env python3
"""
Convert article.md to PDF using markdown-pdf library
"""

import os
from markdown_pdf import MarkdownPdf, Section

def convert_markdown_to_pdf():
    """Convert the article.md file to a well-formatted PDF"""
    
    # Read the markdown file
    markdown_file = "article.md"
    if not os.path.exists(markdown_file):
        print(f"Error: {markdown_file} not found!")
        return
    
    with open(markdown_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Create PDF with table of contents up to level 3 and optimization
    pdf = MarkdownPdf(toc_level=3, optimize=True)
    
    # Custom CSS for better formatting
    custom_css = """
    body {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
        line-height: 1.6;
        color: #333;
        max-width: 800px;
        margin: 0 auto;
        padding: 20px;
    }
    
    h1 {
        color: #2c3e50;
        border-bottom: 3px solid #3498db;
        padding-bottom: 10px;
        margin-top: 30px;
        font-size: 2.2em;
    }
    
    h2 {
        color: #34495e;
        border-bottom: 2px solid #bdc3c7;
        padding-bottom: 8px;
        margin-top: 25px;
        font-size: 1.8em;
    }
    
    h3 {
        color: #34495e;
        margin-top: 20px;
        font-size: 1.4em;
    }
    
    h4 {
        color: #7f8c8d;
        margin-top: 15px;
        font-size: 1.2em;
    }
    
    code {
        background-color: #f8f9fa;
        padding: 2px 6px;
        border-radius: 3px;
        font-family: 'SF Mono', Monaco, 'Cascadia Code', 'Roboto Mono', Consolas, 'Courier New', monospace;
        font-size: 0.9em;
        color: #e74c3c;
    }
    
    pre {
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 6px;
        padding: 16px;
        overflow-x: auto;
        margin: 16px 0;
    }
    
    pre code {
        background-color: transparent;
        padding: 0;
        color: #333;
    }
    
    blockquote {
        border-left: 4px solid #3498db;
        padding-left: 20px;
        margin: 16px 0;
        color: #7f8c8d;
        font-style: italic;
    }
    
    table {
        border-collapse: collapse;
        width: 100%;
        margin: 16px 0;
    }
    
    table, th, td {
        border: 1px solid #bdc3c7;
    }
    
    th {
        background-color: #3498db;
        color: white;
        padding: 12px;
        text-align: left;
    }
    
    td {
        padding: 12px;
    }
    
    tr:nth-child(even) {
        background-color: #f8f9fa;
    }
    
    ul, ol {
        padding-left: 25px;
        margin: 12px 0;
    }
    
    li {
        margin: 6px 0;
    }
    
    a {
        color: #3498db;
        text-decoration: none;
    }
    
    a:hover {
        text-decoration: underline;
    }
    
    .highlight {
        background-color: #fff3cd;
        padding: 2px 4px;
        border-radius: 3px;
    }
    
    strong {
        color: #2c3e50;
        font-weight: 600;
    }
    
    hr {
        border: none;
        border-top: 2px solid #bdc3c7;
        margin: 30px 0;
    }
    """
    
    # Add the content as a single section with custom CSS
    pdf.add_section(Section(content, toc=True), user_css=custom_css)
    
    # Set PDF metadata
    pdf.meta["title"] = "Building AI Agents That Actually Remember: A Deep Dive into LangGraph + Mem0"
    pdf.meta["author"] = "Denis Kisina"
    pdf.meta["subject"] = "AI Agents, LangGraph, Mem0, Machine Learning, Memory Systems"
    pdf.meta["keywords"] = "AI, Agents, Memory, LangGraph, Mem0, Python, Machine Learning, Chatbots"
    
    # Save the PDF
    output_file = "article.pdf"
    pdf.save(output_file)
    
    print(f"✅ Successfully converted {markdown_file} to {output_file}")
    print(f"📄 File saved: {os.path.abspath(output_file)}")
    
    # Check file size
    if os.path.exists(output_file):
        file_size = os.path.getsize(output_file)
        print(f"📊 File size: {file_size / 1024:.1f} KB")

if __name__ == "__main__":
    convert_markdown_to_pdf()