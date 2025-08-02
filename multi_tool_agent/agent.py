import datetime
from zoneinfo import ZoneInfo
from typing import Optional
import asyncio
from google.adk.agents import Agent
# from google.adk.sessions import InMemorySessionService
# from google.adk.memory import InMemoryMemoryService
# from google.adk.tools import load_memory

# Initialize services for memory and session management
# session_service = InMemorySessionService()
# memory_service = InMemoryMemoryService()

# Constants
APP_NAME = "meal_tracker_app"
USER_ID = "default_user"

meal_storage = []

# Basic food database with calories per 100g and nutritional benefits
FOOD_DATABASE = {
    "apple": {"calories_per_100g": 52, "benefits": "Rich in fiber, vitamin C, and antioxidants"},
    "banana": {"calories_per_100g": 89, "benefits": "High in potassium, vitamin B6, and natural sugars"},
    "chicken breast": {"calories_per_100g": 165, "benefits": "High protein, low fat, rich in niacin and selenium"},
    "rice": {"calories_per_100g": 130, "benefits": "Good source of carbohydrates and energy"},
    "broccoli": {"calories_per_100g": 34, "benefits": "High in vitamin C, vitamin K, and fiber"},
    "salmon": {"calories_per_100g": 208, "benefits": "Rich in omega-3 fatty acids, protein, and vitamin D"},
    "eggs": {"calories_per_100g": 155, "benefits": "Complete protein source, rich in choline and vitamin B12"},
    "bread": {"calories_per_100g": 265, "benefits": "Source of carbohydrates, B vitamins, and fiber"},
    "milk": {"calories_per_100g": 42, "benefits": "Rich in calcium, protein, and vitamin D"},
    "pasta": {"calories_per_100g": 131, "benefits": "Good source of carbohydrates and energy"}
}

def log_meal(food: str, weight: float, hours: Optional[str] = None) -> dict:
    """Logs a meal with food name, weight, and time, calculating calories and benefits.
    Stores the information in memory for future reference.
    
    Args:
        food (str): The name of the food/meal consumed.
        weight (float): The weight of the food in grams.
        hours (Optional[str]): Time when meal was consumed (HH:MM format). Defaults to current time.
    
    Returns:
        dict: Status, meal log details, calculated calories, and nutritional benefits.
    """
    try:
        # Get or create session for meal storage
        session_id = f"meal_session_{datetime.datetime.now().strftime('%Y%m%d')}"
        
        # Determine the time
        if hours is None:
            meal_time = datetime.datetime.now().strftime("%H:%M")
        else:
            # Validate time format
            try:
                datetime.datetime.strptime(hours, "%H:%M")
                meal_time = hours
            except ValueError:
                return {
                    "status": "error",
                    "error_message": "Invalid time format. Please use HH:MM format (e.g., '14:30')."
                }
        
        # Get current date
        meal_date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        # Look up food in database (case-insensitive)
        food_lower = food.lower().strip()
        food_info = None
        
        for food_key in FOOD_DATABASE:
            if food_key in food_lower or food_lower in food_key:
                food_info = FOOD_DATABASE[food_key]
                break
        
        if food_info is None:
            # Default values for unknown foods
            calories_per_100g = 100  # Default estimate
            benefits = "Nutritional information not available in database"
        else:
            calories_per_100g = food_info["calories_per_100g"]
            benefits = food_info["benefits"]
        
        # Calculate total calories based on weight
        total_calories = round((calories_per_100g * weight) / 100, 1)
        
        # Create meal entry
        meal_entry = {
            "id": len(meal_storage) + 1,
            "food": food,
            "weight_grams": weight,
            "date": meal_date,
            "time": meal_time,
            "calories": total_calories,
            "calories_per_100g": calories_per_100g,
            "benefits": benefits,
            "logged_at": datetime.datetime.now().isoformat()
        }
        
        # Store in local storage for immediate access
        meal_storage.append(meal_entry)
        
        # Create a formatted message for memory storage
        memory_content = f"On {meal_date} at {meal_time}, user ate {weight}g of {food}, consuming {total_calories} calories. Nutritional benefits: {benefits}"
        
        return {
            "status": "success",
            "message": f"Meal logged successfully! ID: {meal_entry['id']}. Meal information saved to memory.",
            "meal_details": {
                "food": food,
                "weight": f"{weight}g",
                "time": f"{meal_date} at {meal_time}",
                "calories": f"{total_calories} kcal",
                "benefits": benefits
            },
            "total_meals_logged": len(meal_storage),
            "memory_note": "This meal has been recorded and can be retrieved later for dietary analysis."
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to log meal: {str(e)}"
        }


def get_meal_summary(date: Optional[str] = None) -> dict:
    """Provides a comprehensive summary of logged meals, with optional date filtering.
    Uses memory to provide historical context and insights.
    
    Args:
        date (Optional[str]): Date to filter logs (YYYY-MM-DD format). If None, returns all logs.
    
    Returns:
        dict: Comprehensive meal summary with nutritional analysis.
    """
    try:
        if not meal_storage:
            return {
                "status": "success",
                "message": "No meals logged yet. Start logging meals to see your nutritional summary!",
                "summary": {
                    "total_meals": 0,
                    "total_calories": 0,
                    "date_range": "none"
                }
            }
        
        # Filter by date if provided
        if date:
            try:
                datetime.datetime.strptime(date, "%Y-%m-%d")
                filtered_logs = [meal for meal in meal_storage if meal["date"] == date]
                date_filter_text = f"for {date}"
            except ValueError:
                return {
                    "status": "error",
                    "error_message": "Invalid date format. Please use YYYY-MM-DD format (e.g., '2025-08-02')."
                }
        else:
            filtered_logs = meal_storage
            date_filter_text = "for all recorded dates"
        
        if not filtered_logs:
            return {
                "status": "success",
                "message": f"No meals found {date_filter_text}.",
                "summary": {
                    "total_meals": 0,
                    "total_calories": 0,
                    "date_range": date if date else "none"
                }
            }
        
        # Calculate nutritional summary
        total_calories = sum(meal["calories"] for meal in filtered_logs)
        total_weight = sum(meal["weight_grams"] for meal in filtered_logs)
        
        # Group by food type for analysis
        food_breakdown = {}
        for meal in filtered_logs:
            food = meal["food"]
            if food not in food_breakdown:
                food_breakdown[food] = {
                    "count": 0,
                    "total_weight": 0,
                    "total_calories": 0,
                    "benefits": meal["benefits"]
                }
            food_breakdown[food]["count"] += 1
            food_breakdown[food]["total_weight"] += meal["weight_grams"]
            food_breakdown[food]["total_calories"] += meal["calories"]
        
        # Create daily timeline if showing single day
        timeline = []
        if date:
            timeline = sorted(filtered_logs, key=lambda x: x["time"])
        
        # Generate insights
        insights = []
        if total_calories > 0:
            avg_calories_per_meal = round(total_calories / len(filtered_logs), 1)
            insights.append(f"Average calories per meal: {avg_calories_per_meal} kcal")
            
            if total_calories > 2000:
                insights.append("High caloric intake - consider balanced portions")
            elif total_calories < 1200:
                insights.append("Low caloric intake - ensure adequate nutrition")
            else:
                insights.append("Moderate caloric intake - good balance")
        
        return {
            "status": "success",
            "summary": {
                "date_range": date if date else f"{min(m['date'] for m in filtered_logs)} to {max(m['date'] for m in filtered_logs)}",
                "total_meals": len(filtered_logs),
                "total_calories": round(total_calories, 1),
                "total_weight_grams": round(total_weight, 1),
                "food_breakdown": food_breakdown,
                "timeline": timeline if date else [],
                "insights": insights,
                "detailed_logs": filtered_logs
            },
            "memory_note": "Use the memory tool to get more detailed historical dietary patterns and recommendations."
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to generate meal summary: {str(e)}"
        }


def get_food_info(food: str) -> dict:
    """Retrieves nutritional information for a specified food item.

    Args:
        food (str): The name of the food item to retrieve information for.

    Returns:
        dict: status and result or error msg.
    """
    food = food.lower()
    if food in FOOD_DATABASE:
        info = FOOD_DATABASE[food]
        return {
            "status": "success",
            "info": {
                "calories_per_100g": info["calories_per_100g"],
                "benefits": info["benefits"]
            }
        }
    else:
        return {
            "status": "error",
            "error_message": f"Information for '{food}' is not available."
        }

root_agent = Agent(
    name="meal_tracker_agent",
    model="gemini-2.0-flash",
    description=(
        "Advanced meal tracking and nutrition agent that helps users log meals, "
        "track calories and nutritional benefits, and provides comprehensive dietary summaries. "
        "Uses memory to maintain long-term dietary history and provide personalized insights."
    ),
    instruction=(
        "You are a helpful nutrition and meal tracking agent. You can:\n"
        "1. Log meals with detailed nutritional information\n"
        "2. Provide comprehensive meal summaries and dietary analysis\n"
        "3. Look up nutritional information for foods\n"
        "4. Use memory to recall past meals and provide personalized dietary insights\n"
        "5. Track caloric intake and provide nutritional recommendations\n\n"
        "Always be encouraging and provide helpful nutritional guidance. "
    ),
    tools=[log_meal, get_meal_summary, get_food_info],
)

# Memory-enabled runner setup (following memoryseason.py pattern)
# async def create_meal_tracker_runner():
#     """Creates a Runner instance with memory and session services configured."""
#     from google.adk.runners import Runner
    
#     runner = Runner(
#         agent=root_agent,
#         app_name=APP_NAME,
#         session_service=session_service,
#         memory_service=memory_service
#     )
#     return runner

# async def save_meals_to_memory():
#     """Save current meal logs to memory for long-term storage."""
#     try:
#         if not meal_storage:
#             return {"status": "info", "message": "No meals to save to memory"}
        
#         # Create a session with meal data for memory storage
#         session_id = f"meal_memory_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
#         # Create session
#         await session_service.create_session(
#             app_name=APP_NAME,
#             user_id=USER_ID,
#             session_id=session_id
#         )
        
#         # Add meal summary to session (this will be stored in memory)
#         summary = get_meal_summary()
#         memory_content = f"Meal Summary: {summary}"
        
#         # The memory service will automatically capture this when the session is added
#         print(f"Prepared meal data for memory storage: {len(meal_storage)} meals")
        
#         return {
#             "status": "success", 
#             "message": f"Prepared {len(meal_storage)} meals for memory storage",
#             "session_id": session_id
#         }
        
#     except Exception as e:
#         return {
#             "status": "error", 
#             "error_message": f"Failed to save meals to memory: {str(e)}"
#         }
