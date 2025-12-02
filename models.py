from typing import Optional
from pydantic import BaseModel, Field


class RFPDocument(BaseModel):
    """
    Represents a Request for Proposal (RFP) document with extracted information.
    
    This model stores structured data extracted from RFP documents including
    basic identification, requirements, and contact information.
    """
    id: Optional[int] = Field(default=None, description="Unique identifier for the RFP document")
    title: str = Field(description="Title or subject of the RFP")
    company: str = Field(description="Name of the company issuing the RFP")
    description: Optional[str] = Field(default=None, description="Detailed description of the project or requirements")
    requirements: Optional[str] = Field(default=None, description="Specific technical or business requirements")
    contact: Optional[str] = Field(default=None, description="Contact information for inquiries")
    deadline: Optional[str] = Field(default=None, description="Submission deadline for proposals")
    budget: Optional[str] = Field(default=None, description="Budget range or financial information")


class ChatMessage(BaseModel):
    """
    Represents a single message in the chat conversation.
    
    Used to store both user inputs and assistant responses in the chat interface.
    """
    role: str = Field(description="Role of the message sender ('user', 'assistant', or 'system')")
    content: str = Field(description="The actual message content")