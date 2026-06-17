import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
RUNWAY_API_KEY = os.getenv("RUNWAY_API_KEY")

# Constants for the pipeline
MAX_SEGMENT_DURATION = 60
MIN_SEGMENT_DURATION = 15
NUM_SEGMENTS = 5
RUNWAY_POLL_INTERVAL = 5
RUNWAY_TIMEOUT = 180
