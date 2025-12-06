from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import bcrypt
import jwt
from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration
import base64
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-super-secret-jwt-key')
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30  # 30 days

# Security
security = HTTPBearer()

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
class UserSignup(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    token: str

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TodoList(BaseModel):
    user_id: str
    type: str  # daily, weekly, monthly, annually
    tasks: List[Task] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TodoListCreate(BaseModel):
    type: str
    tasks: List[Task]

class DiaryEntry(BaseModel):
    user_id: str
    date: str  # YYYY-MM-DD format
    photos: List[str] = []  # base64 images
    note: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

class DiaryEntryCreate(BaseModel):
    date: str
    photos: List[str] = []
    note: str = ""

class Rating(BaseModel):
    user_id: str
    date: str  # YYYY-MM-DD format
    success: int  # 1-10
    sociality: int  # 1-10
    mood: int  # 1-10
    avatar_image: Optional[str] = None  # base64 image
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RatingCreate(BaseModel):
    date: str
    success: int
    sociality: int
    mood: int

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def generate_avatar_image(success: int, sociality: int, mood: int) -> str:
    """Generate avatar based on ratings using OpenAI"""
    try:
        # Calculate average score
        avg_score = (success + sociality + mood) / 3
        
        # Create prompt based on scores
        if avg_score >= 8:
            emotion = "extremely happy, energetic, and confident"
            colors = "bright, vibrant colors with golden highlights"
        elif avg_score >= 6:
            emotion = "happy and content"
            colors = "warm, pleasant colors"
        elif avg_score >= 4:
            emotion = "neutral and calm"
            colors = "balanced, moderate colors"
        else:
            emotion = "tired and low energy"
            colors = "muted, cool colors"
        
        prompt = f"A simple, minimalist cartoon avatar character that looks {emotion}. The character should be cute and expressive with {colors}. Simple background. Digital art style, clean lines."
        
        # Generate image using OpenAI
        image_gen = OpenAIImageGeneration(api_key=os.environ.get('EMERGENT_LLM_KEY'))
        images = await image_gen.generate_images(
            prompt=prompt,
            model="gpt-image-1",
            number_of_images=1
        )
        
        if images and len(images) > 0:
            image_base64 = base64.b64encode(images[0]).decode('utf-8')
            return image_base64
        else:
            raise HTTPException(status_code=500, detail="Failed to generate avatar")
    except Exception as e:
        logging.error(f"Error generating avatar: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Avatar generation failed: {str(e)}")

# Auth Routes
@api_router.post("/auth/signup", response_model=UserResponse)
async def signup(user_data: UserSignup):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    hashed_pw = hash_password(user_data.password)
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password": hashed_pw,
        "created_at": datetime.utcnow()
    }
    
    await db.users.insert_one(user)
    
    # Create token
    token = create_access_token({"user_id": user_id})
    
    return UserResponse(
        id=user_id,
        email=user_data.email,
        name=user_data.name,
        token=token
    )

@api_router.post("/auth/login", response_model=UserResponse)
async def login(user_data: UserLogin):
    # Find user
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create token
    token = create_access_token({"user_id": user["id"]})
    
    return UserResponse(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        token=token
    )

# Todo Routes
@api_router.get("/todos/{list_type}")
async def get_todos(list_type: str, user_id: str = Depends(get_current_user)):
    todo_list = await db.todos.find_one({"user_id": user_id, "type": list_type})
    if not todo_list:
        return {"tasks": []}
    return {"tasks": todo_list.get("tasks", [])}

@api_router.post("/todos/{list_type}")
async def save_todos(list_type: str, todo_data: TodoListCreate, user_id: str = Depends(get_current_user)):
    # Update or insert
    result = await db.todos.update_one(
        {"user_id": user_id, "type": list_type},
        {"$set": {"tasks": [task.dict() for task in todo_data.tasks], "created_at": datetime.utcnow()}},
        upsert=True
    )
    return {"success": True, "tasks": todo_data.tasks}

# Diary Routes
@api_router.get("/diary/{date}")
async def get_diary_entry(date: str, user_id: str = Depends(get_current_user)):
    entry = await db.diary.find_one({"user_id": user_id, "date": date})
    if not entry:
        return {"photos": [], "note": ""}
    return {"photos": entry.get("photos", []), "note": entry.get("note", "")}

@api_router.post("/diary")
async def save_diary_entry(entry_data: DiaryEntryCreate, user_id: str = Depends(get_current_user)):
    # Validate max 3 photos
    if len(entry_data.photos) > 3:
        raise HTTPException(status_code=400, detail="Maximum 3 photos allowed per day")
    
    # Update or insert
    await db.diary.update_one(
        {"user_id": user_id, "date": entry_data.date},
        {"$set": {
            "photos": entry_data.photos,
            "note": entry_data.note,
            "created_at": datetime.utcnow()
        }},
        upsert=True
    )
    return {"success": True}

# Rating Routes
@api_router.get("/ratings/{date}")
async def get_rating(date: str, user_id: str = Depends(get_current_user)):
    rating = await db.ratings.find_one({"user_id": user_id, "date": date})
    if not rating:
        return None
    return {
        "success": rating.get("success"),
        "sociality": rating.get("sociality"),
        "mood": rating.get("mood"),
        "avatar_image": rating.get("avatar_image")
    }

@api_router.post("/ratings")
async def save_rating(rating_data: RatingCreate, user_id: str = Depends(get_current_user)):
    # Validate ratings
    if not (1 <= rating_data.success <= 10 and 1 <= rating_data.sociality <= 10 and 1 <= rating_data.mood <= 10):
        raise HTTPException(status_code=400, detail="Ratings must be between 1 and 10")
    
    # Generate avatar
    avatar_image = await generate_avatar_image(
        rating_data.success,
        rating_data.sociality,
        rating_data.mood
    )
    
    # Save rating
    await db.ratings.update_one(
        {"user_id": user_id, "date": rating_data.date},
        {"$set": {
            "success": rating_data.success,
            "sociality": rating_data.sociality,
            "mood": rating_data.mood,
            "avatar_image": avatar_image,
            "created_at": datetime.utcnow()
        }},
        upsert=True
    )
    
    return {
        "success": True,
        "avatar_image": avatar_image
    }

@api_router.get("/ratings/latest")
async def get_latest_rating(user_id: str = Depends(get_current_user)):
    rating = await db.ratings.find_one(
        {"user_id": user_id},
        sort=[("created_at", -1)]
    )
    if not rating:
        return None
    return {
        "date": rating.get("date"),
        "success": rating.get("success"),
        "sociality": rating.get("sociality"),
        "mood": rating.get("mood"),
        "avatar_image": rating.get("avatar_image")
    }

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
