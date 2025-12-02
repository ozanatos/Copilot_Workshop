import os
import json
from typing import List
from openai import AzureOpenAI
from dotenv import load_dotenv
from models import RFPDocument

# Load environment variables
load_dotenv()

# Constants
RFP_DOCUMENTS_FILE = "rfp_documents.json"

def get_client() -> AzureOpenAI:
    """
    Returns an AzureOpenAI client instance initialized from environment variables.
    
    Required environment variables:
    - AZURE_OPENAI_API_KEY
    - AZURE_OPENAI_ENDPOINT
    - AZURE_OPENAI_API_VERSION
    
    Returns:
        AzureOpenAI: Configured Azure OpenAI client instance
    """
    return AzureOpenAI(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION")
    )


def load_rfp_documents() -> List[RFPDocument]:
    """
    Load RFP documents from JSON file.
    
    Returns:
        List[RFPDocument]: List of RFP documents, empty list if file doesn't exist
    """
    try:
        if os.path.exists(RFP_DOCUMENTS_FILE):
            with open(RFP_DOCUMENTS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [RFPDocument(**doc) for doc in data]
        else:
            return []
    except (json.JSONDecodeError, FileNotFoundError, KeyError):
        return []


def save_rfp_documents(documents: List[RFPDocument]) -> None:
    """
    Save RFP documents to JSON file with pretty formatting.
    
    Args:
        documents (List[RFPDocument]): List of RFP documents to save
    """
    with open(RFP_DOCUMENTS_FILE, 'w', encoding='utf-8') as f:
        data = [doc.model_dump() for doc in documents]
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_next_rfp_id(documents: List[RFPDocument]) -> int:
    """
    Get the next auto-incrementing ID for a new RFP document.
    
    Args:
        documents (List[RFPDocument]): Existing list of RFP documents
        
    Returns:
        int: Next available ID
    """
    if not documents:
        return 1
    
    max_id = max(doc.id for doc in documents if doc.id is not None)
    return max_id + 1 if max_id is not None else 1


def show_document_summary(doc: RFPDocument) -> str:
    """
    Generate a Markdown snippet summarizing one RFP document.
    
    Args:
        doc (RFPDocument): The RFP document to summarize
        
    Returns:
        str: Markdown formatted summary
    """
    summary = f"## {doc.title}\n\n"
    summary += f"**Company:** {doc.company}\n\n"
    
    if doc.id is not None:
        summary += f"**ID:** {doc.id}\n\n"
    
    if doc.description:
        summary += f"**Description:** {doc.description}\n\n"
    
    if doc.requirements:
        summary += f"**Requirements:** {doc.requirements}\n\n"
    
    if doc.deadline:
        summary += f"**Deadline:** {doc.deadline}\n\n"
    
    if doc.budget:
        summary += f"**Budget:** {doc.budget}\n\n"
    
    if doc.contact:
        summary += f"**Contact:** {doc.contact}\n\n"
    
    return summary.strip()


def show_document_table(docs: List[RFPDocument]) -> str:
    """
    Generate a Markdown table with RFP document information.
    
    Args:
        docs (List[RFPDocument]): List of RFP documents
        
    Returns:
        str: Markdown formatted table with columns ID | Title | Company | Deadline
    """
    if not docs:
        return "No documents available."
    
    table = "| ID | Title | Company | Deadline |\n"
    table += "|----|----|----|----|\\n"
    
    for doc in docs:
        doc_id = str(doc.id) if doc.id is not None else "N/A"
        title = doc.title if doc.title else "N/A"
        company = doc.company if doc.company else "N/A"
        deadline = doc.deadline if doc.deadline else "N/A"
        
        table += f"| {doc_id} | {title} | {company} | {deadline} |\\n"
    
    return table


def extract_rfp_info(text: str, client: AzureOpenAI) -> RFPDocument:
    """
    Extract RFP information from text using Azure OpenAI with structured outputs.
    
    Args:
        text (str): The raw text content of the RFP document
        client (AzureOpenAI): Azure OpenAI client instance
        
    Returns:
        RFPDocument: Validated RFP document model with extracted information
    """
    # Define the extraction schema for structured outputs
    rfp_schema = {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "The title or subject of the RFP"
            },
            "company": {
                "type": "string", 
                "description": "The name of the company issuing the RFP"
            },
            "description": {
                "type": ["string", "null"],
                "description": "Detailed description of the project or requirements"
            },
            "requirements": {
                "type": ["string", "null"],
                "description": "Specific technical or business requirements"
            },
            "contact": {
                "type": ["string", "null"],
                "description": "Contact information for inquiries"
            },
            "deadline": {
                "type": ["string", "null"],
                "description": "Submission deadline for proposals"
            },
            "budget": {
                "type": ["string", "null"],
                "description": "Budget range or financial information"
            }
        },
        "required": ["title", "company"],
        "additionalProperties": False
    }
    
    # System prompt for extraction
    system_prompt = """You are an expert at extracting structured information from Request for Proposal (RFP) documents.

Your task is to carefully read the provided RFP text and extract the following information:
- title: The main title or subject of the RFP
- company: The name of the organization issuing the RFP  
- description: A comprehensive description of what the RFP is requesting
- requirements: Specific technical, functional, or business requirements
- contact: Contact information (email, phone, person name, etc.)
- deadline: Submission deadline or important dates
- budget: Budget information, cost estimates, or financial constraints

Extract the information accurately and completely. If any field cannot be determined from the text, set it to null.
Return the information as a structured JSON object."""

    try:
        # Call Azure OpenAI with JSON mode for compatibility
        response = client.chat.completions.create(
            model=os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
            messages=[
                {"role": "system", "content": system_prompt + "\n\nRespond with valid JSON only."},
                {"role": "user", "content": f"Extract RFP information from this document:\n\n{text}"}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        
        # Parse the JSON response
        extracted_data = json.loads(response.choices[0].message.content)
        
        # Clean up the data - ensure None values for missing fields and handle arrays/objects
        requirements = extracted_data.get("requirements")
        if isinstance(requirements, list):
            requirements = "\n".join(f"• {req}" for req in requirements) if requirements else None
        
        contact = extracted_data.get("contact")
        if isinstance(contact, dict):
            # Format contact object as string
            contact_parts = []
            if contact.get("name"):
                contact_parts.append(f"Name: {contact['name']}")
            if contact.get("title"):
                contact_parts.append(f"Title: {contact['title']}")
            if contact.get("email"):
                contact_parts.append(f"Email: {contact['email']}")
            if contact.get("phone"):
                contact_parts.append(f"Phone: {contact['phone']}")
            contact = "\n".join(contact_parts) if contact_parts else None
        
        cleaned_data = {
            "title": extracted_data.get("title", "Unknown Title"),
            "company": extracted_data.get("company", "Unknown Company"),
            "description": extracted_data.get("description") or None,
            "requirements": requirements or None,
            "contact": contact or None,
            "deadline": extracted_data.get("deadline") or None,
            "budget": extracted_data.get("budget") or None
        }
        
        # Validate and create RFPDocument using Pydantic
        rfp_document = RFPDocument.model_validate(cleaned_data)
        
        return rfp_document
        
    except Exception as e:
        # Fallback: create a basic document if extraction fails
        return RFPDocument(
            title=f"Failed to extract - {str(e)[:50]}...",
            company="Unknown",
            description=f"Extraction failed. Original text preview: {text[:200]}..."
        )


def get_tool_definitions() -> List[dict]:
    """
    Get function calling tool definitions for OpenAI API.
    
    Returns:
        List[dict]: List of tool definitions following OpenAI function calling schema
    """
    return [
        {
            "type": "function",
            "function": {
                "name": "show_document_summary",
                "description": "Generate a Markdown summary for one or more RFP documents by their IDs",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ids": {
                            "type": "array",
                            "items": {
                                "type": "integer"
                            },
                            "description": "Array of document IDs to summarize"
                        }
                    },
                    "required": ["ids"],
                    "additionalProperties": False
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "show_document_table",
                "description": "Generate a Markdown table showing overview information for one or more RFP documents by their IDs",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ids": {
                            "type": "array",
                            "items": {
                                "type": "integer"
                            },
                            "description": "Array of document IDs to include in the table"
                        }
                    },
                    "required": ["ids"],
                    "additionalProperties": False
                }
            }
        }
    ]


def get_completion(messages: List[dict], docs_context: str, client: AzureOpenAI) -> str:
    """
    Get chat completion with function calling support for RFP document operations.
    
    Args:
        messages (List[dict]): List of chat messages with role and content
        docs_context (str): Context containing available RFP documents (JSON or Markdown)
        client (AzureOpenAI): Azure OpenAI client instance
        
    Returns:
        str: Assistant's response or formatted tool output
    """
    # Prepend system message with document context
    system_message = {
        "role": "system",
        "content": f"""You are an AI assistant helping with RFP (Request for Proposal) document analysis and management.

Available RFP Documents:
{docs_context}

You can use the following tools to help users:
- show_document_summary: Generate detailed summaries for specific document IDs
- show_document_table: Generate overview tables for specific document IDs

When users ask about specific documents, use the appropriate tools. For general questions, provide helpful responses based on the document context."""
    }
    
    # Combine system message with user messages
    full_messages = [system_message] + messages
    
    try:
        # Get tool definitions
        tools = get_tool_definitions()
        
        # Call Azure OpenAI with function calling
        response = client.chat.completions.create(
            model=os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
            messages=full_messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.7
        )
        
        response_message = response.choices[0].message
        
        # Check if the response contains tool calls
        if response_message.tool_calls:
            # Process each tool call
            tool_results = []
            
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                if function_name == "show_document_summary":
                    # Get the requested document IDs
                    doc_ids = function_args.get("ids", [])
                    documents = load_rfp_documents()
                    
                    # Find documents by ID and generate summaries
                    summaries = []
                    for doc_id in doc_ids:
                        doc = next((d for d in documents if d.id == doc_id), None)
                        if doc:
                            summaries.append(show_document_summary(doc))
                        else:
                            summaries.append(f"Document with ID {doc_id} not found.")
                    
                    tool_results.append("\n\n---\n\n".join(summaries))
                    
                elif function_name == "show_document_table":
                    # Get the requested document IDs
                    doc_ids = function_args.get("ids", [])
                    documents = load_rfp_documents()
                    
                    # Filter documents by ID
                    filtered_docs = [d for d in documents if d.id in doc_ids]
                    if not filtered_docs:
                        tool_results.append(f"No documents found for IDs: {doc_ids}")
                    else:
                        tool_results.append(show_document_table(filtered_docs))
                
                else:
                    tool_results.append(f"Unknown function: {function_name}")
            
            # Return combined tool results
            return "\n\n".join(tool_results)
        
        else:
            # Return the assistant's regular response
            return response_message.content or "No response generated."
            
    except Exception as e:
        return f"Error processing request: {str(e)}"