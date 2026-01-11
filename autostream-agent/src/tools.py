"""
Lead Capture Tools for AutoStream Agent
Handles the mock API function for capturing leads.
"""

from typing import Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime


@dataclass
class LeadInfo:
    """Data class for lead information."""
    name: Optional[str] = None
    email: Optional[str] = None
    platform: Optional[str] = None
    captured_at: Optional[str] = None
    
    def is_complete(self) -> bool:
        """Check if all required fields are filled."""
        return all([self.name, self.email, self.platform])
    
    def get_missing_fields(self) -> list:
        """Get list of missing required fields."""
        missing = []
        if not self.name:
            missing.append("name")
        if not self.email:
            missing.append("email")
        if not self.platform:
            missing.append("creator platform (e.g., YouTube, Instagram, TikTok)")
        return missing
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "email": self.email,
            "platform": self.platform,
            "captured_at": self.captured_at
        }


def mock_lead_capture(name: str, email: str, platform: str) -> Dict[str, Any]:
    """
    Mock API function to capture lead information.
    
    Args:
        name: Lead's full name
        email: Lead's email address
        platform: Creator platform (YouTube, Instagram, etc.)
    
    Returns:
        Dictionary with capture status and details
    """
    # Simulate API call
    print(f"\n{'='*50}")
    print("🎯 LEAD CAPTURE API CALLED")
    print(f"{'='*50}")
    print(f"Lead captured successfully: {name}, {email}, {platform}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"{'='*50}\n")
    
    return {
        "success": True,
        "message": f"Lead captured successfully: {name}, {email}, {platform}",
        "data": {
            "name": name,
            "email": email,
            "platform": platform,
            "captured_at": datetime.now().isoformat()
        }
    }


def validate_email(email: str) -> bool:
    """Basic email validation."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_platform(platform: str) -> bool:
    """Validate if platform is recognized."""
    valid_platforms = [
        "youtube", "instagram", "tiktok", "twitter", "x",
        "facebook", "twitch", "linkedin", "snapchat", "other"
    ]
    return platform.lower().strip() in valid_platforms


class LeadCaptureManager:
    """Manages the lead capture process."""
    
    def __init__(self):
        self.current_lead = LeadInfo()
        self.capture_mode = False
        self.captured_leads = []
    
    def start_capture(self):
        """Start the lead capture process."""
        self.capture_mode = True
        self.current_lead = LeadInfo()
    
    def update_lead_info(self, name: str = None, email: str = None, platform: str = None):
        """Update the current lead information."""
        if name:
            self.current_lead.name = name
        if email:
            self.current_lead.email = email
        if platform:
            self.current_lead.platform = platform
    
    def can_capture(self) -> bool:
        """Check if we have all required information to capture the lead."""
        return self.current_lead.is_complete()
    
    def capture_lead(self) -> Dict[str, Any]:
        """Capture the lead if all information is available."""
        if not self.can_capture():
            return {
                "success": False,
                "message": "Missing required information",
                "missing_fields": self.current_lead.get_missing_fields()
            }
        
        # Call the mock API
        result = mock_lead_capture(
            self.current_lead.name,
            self.current_lead.email,
            self.current_lead.platform
        )
        
        if result["success"]:
            self.current_lead.captured_at = result["data"]["captured_at"]
            self.captured_leads.append(self.current_lead)
            self.capture_mode = False
            # Reset for next lead
            self.current_lead = LeadInfo()
        
        return result
    
    def get_next_question(self) -> str:
        """Get the next question to ask based on missing information."""
        missing = self.current_lead.get_missing_fields()
        
        if not missing:
            return None
        
        field = missing[0]
        questions = {
            "name": "What is your name?",
            "email": "What is your email address?",
            "creator platform (e.g., YouTube, Instagram, TikTok)": "Which platform do you create content on? (e.g., YouTube, Instagram, TikTok)"
        }
        
        return questions.get(field, f"Please provide your {field}")
    
    def reset(self):
        """Reset the lead capture state."""
        self.current_lead = LeadInfo()
        self.capture_mode = False


if __name__ == "__main__":
    # Test lead capture
    print("Testing Lead Capture Module\n")
    
    manager = LeadCaptureManager()
    manager.start_capture()
    
    print("Starting lead capture process...")
    print(f"Missing fields: {manager.current_lead.get_missing_fields()}")
    print(f"Next question: {manager.get_next_question()}\n")
    
    manager.update_lead_info(name="John Doe")
    print(f"After adding name - Missing: {manager.current_lead.get_missing_fields()}")
    print(f"Next question: {manager.get_next_question()}\n")
    
    manager.update_lead_info(email="john@example.com")
    print(f"After adding email - Missing: {manager.current_lead.get_missing_fields()}")
    print(f"Next question: {manager.get_next_question()}\n")
    
    manager.update_lead_info(platform="YouTube")
    print(f"After adding platform - Missing: {manager.current_lead.get_missing_fields()}")
    print(f"Can capture: {manager.can_capture()}\n")
    
    result = manager.capture_lead()
    print(f"\nCapture result: {result}")
