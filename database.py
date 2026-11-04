from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY
from datetime import datetime, timedelta, timezone

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_or_create_user(telegram_id: int):
    res = supabase.table("users").select("*").eq("telegram_id", telegram_id).execute()
    if not res.data:
        supabase.table("users").insert({"telegram_id": telegram_id, "language": "en"}).execute()
        return "en"
    return res.data[0].get("language", "en")

def set_user_language(telegram_id: int, language: str):
    supabase.table("users").update({"language": language}).eq("telegram_id", telegram_id).execute()

def get_user_language(telegram_id: int):
    res = supabase.table("users").select("language").eq("telegram_id", telegram_id).execute()
    if res.data:
        return res.data[0].get("language", "en")
    return "en"

def get_active_case(user_id: int):
    res = supabase.table("cases").select("*").eq("user_id", user_id).eq("status", "assigned").execute()
    return res.data[0] if res.data else None

def create_unassigned_case(user_id: int, severity: str):
    res = supabase.table("cases").insert({
        "user_id": user_id,
        "responder_id": None,
        "severity": severity,
        "status": "open",
        "last_activity": datetime.now(timezone.utc).isoformat()
    }).execute()
    return res.data[0]

def assign_responder_to_case(case_id: str, responder_id: int):
    res = supabase.table("cases").update({
        "responder_id": responder_id,
        "status": "assigned",
        "last_activity": datetime.now(timezone.utc).isoformat()
    }).eq("id", case_id).execute()
    
    supabase.table("responders").update({
        "active_case_id": case_id
    }).eq("telegram_id", responder_id).execute()
    return res.data[0]

def close_responder_case(responder_id: int, case_id: str):
    supabase.table("cases").update({"status": "closed"}).eq("id", case_id).execute()
    supabase.table("responders").update({"active_case_id": None}).eq("telegram_id", responder_id).execute()

def get_responder_active_case(responder_id: int):
    res = supabase.table("responders").select("active_case_id").eq("telegram_id", responder_id).execute()
    if res.data and res.data[0]["active_case_id"]:
        return res.data[0]["active_case_id"]
    return None

def save_message(case_id: str, sender_type: str, text_content: str = None, file_id: str = None, content_type: str = "text"):
    supabase.table("messages").insert({
        "case_id": case_id,
        "sender_type": sender_type,
        "content_type": content_type,
        "text_content": text_content,
        "file_id": file_id
    }).execute()
    
    # Update the activity timer
    supabase.table("cases").update({"last_activity": datetime.now(timezone.utc).isoformat()}).eq("id", case_id).execute()

# Change these functions in database.py

def get_abandoned_cases(minutes=30):
    """Finds cases that haven't had activity in X minutes."""
    time_threshold = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    res = supabase.table("cases").select("*").eq("status", "assigned").lt("last_activity", time_threshold).execute()
    return res.data

def get_unaccepted_high_risk_cases(minutes=5):
    time_threshold = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    res = supabase.table("cases").select("*").eq("status", "open").eq("severity", "high").lt("created_at", time_threshold).execute()
    return res.data

def add_responder(telegram_id: int, name: str):
    supabase.table("responders").insert({"telegram_id": telegram_id, "name": name, "is_active": True}).execute()

def force_close_case(case_id: str):
    supabase.table("cases").update({"status": "closed"}).eq("id", case_id).execute()
    supabase.table("responders").update({"active_case_id": None}).eq("active_case_id", case_id).execute()

def get_case_stats():
    """Fetches analytics for Today, This Week, This Month, and Ratings (Ethiopian Time)."""
    now_utc = datetime.now(timezone.utc)
    now_eat = now_utc + timedelta(hours=3)
    
    today_start_eat = now_eat.replace(hour=0, minute=0, second=0, microsecond=0)
    today_start_utc = (today_start_eat - timedelta(hours=3)).isoformat()
    
    today_res = supabase.table("cases").select("id", count="exact").gte("created_at", today_start_utc).execute()
    
    week_start = (now_utc - timedelta(days=7)).isoformat()
    week_res = supabase.table("cases").select("id", count="exact").gte("created_at", week_start).execute()
    
    month_start = (now_utc - timedelta(days=30)).isoformat()
    month_res = supabase.table("cases").select("id", count="exact").gte("created_at", month_start).execute()
    
    total_res = supabase.table("cases").select("id", count="exact").execute()

    # Get Ratings
    ratings_res = supabase.table("ratings").select("score").execute()
    total_ratings = len(ratings_res.data)
    avg_rating = 0.0
    if total_ratings > 0:
        total_score = sum(item['score'] for item in ratings_res.data)
        avg_rating = total_score / total_ratings

    return {
        "today": today_res.count,
        "week": week_res.count,
        "month": month_res.count,
        "total": total_res.count,
        "total_ratings": total_ratings,
        "avg_rating": round(avg_rating, 1) # Round to 1 decimal place
    }

def save_rating(case_id: str, responder_id: int, user_id: int, score: int):
    supabase.table("ratings").insert({
        "case_id": case_id,
        "responder_id": responder_id,
        "user_id": user_id,
        "score": score
    }).execute()
def get_responder_ratings():
    """Calculates average rating for each responder."""
    # 1. Get all responders
    responders = supabase.table("responders").select("telegram_id, name").execute()
    
    # 2. Get all ratings
    ratings = supabase.table("ratings").select("responder_id, score").execute()
    
    results = []
    for resp in responders.data:
        resp_id = resp["telegram_id"]
        name = resp["name"]
        
        # Filter ratings for this responder
        resp_ratings = [r["score"] for r in ratings.data if r["responder_id"] == resp_id]
        
        if resp_ratings:
            avg = round(sum(resp_ratings) / len(resp_ratings), 1)
            count = len(resp_ratings)
        else:
            avg = 0.0
            count = 0
            
        results.append({
            "name": name,
            "id": resp_id,
            "avg": avg,
            "count": count
        })
        
    # Sort by highest rating first
    results.sort(key=lambda x: x["avg"], reverse=True)
    return results

def set_close_reason(case_id: str, reason: str):
    supabase.table("cases").update({"close_reason": reason}).eq("id", case_id).execute()

def get_all_cases_for_export():
    """Fetches all cases and their ratings for CSV export."""
    # Fetch all cases
    cases_res = supabase.table("cases").select("*").order("created_at", desc=True).execute()
    cases = cases_res.data
    
    # Fetch all ratings to map them to cases
    ratings_res = supabase.table("ratings").select("case_id, score").execute()
    ratings_map = {r["case_id"]: r["score"] for r in ratings_res.data}
    
    # Combine them
    for case in cases:
        case["rating"] = ratings_map.get(case["id"], "No Rating")
        
    return cases
def get_unanswered_user_messages(minutes=3):
    """Finds assigned cases where the last message was from the user, but it's been > X minutes."""
    time_threshold = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    
    cases = supabase.table("cases").select("id, user_id, responder_id, severity").eq("status", "assigned").execute().data
    silent_cases = []
    
    for case in cases:
        last_msg = supabase.table("messages").select("sender_type, created_at").eq("case_id", case["id"]).order("created_at", desc=True).limit(1).execute().data
        
        if last_msg:
            msg = last_msg[0]
            if msg["sender_type"] == "user" and msg["created_at"] < time_threshold:
                silent_cases.append(case)
                
    return silent_cases

def get_closed_cases(page=0, limit=5):
    """Fetches closed cases with pagination."""
    start = page * limit
    end = start + limit - 1
    
    # Get total count
    total_res = supabase.table("cases").select("id", count="exact").eq("status", "closed").execute()
    total_count = total_res.count
    
    # Get the specific page of closed cases
    res = supabase.table("cases").select("id, severity, close_reason, created_at").eq("status", "closed").order("created_at", desc=True).range(start, end).execute()
    
    return res.data, total_count


def add_supervisor(telegram_id: int, name: str, added_by: int):
    supabase.table("supervisors").insert({"telegram_id": telegram_id, "name": name, "added_by": added_by}).execute()

def is_supervisor(telegram_id: int):
    res = supabase.table("supervisors").select("telegram_id").eq("telegram_id", telegram_id).execute()
    return bool(res.data)

def remove_supervisor(telegram_id: int):
    supabase.table("supervisors").delete().eq("telegram_id", telegram_id).execute()

def get_all_supervisors():
    res = supabase.table("supervisors").select("*").execute()
    return res.data

def add_admin(telegram_id: int, name: str, added_by: int):
    supabase.table("admins").insert({"telegram_id": telegram_id, "name": name, "added_by": added_by}).execute()

def is_admin(telegram_id: int):
    res = supabase.table("admins").select("telegram_id").eq("telegram_id", telegram_id).execute()
    return bool(res.data)

def remove_admin(telegram_id: int):
    supabase.table("admins").delete().eq("telegram_id", telegram_id).execute()

def get_all_admins():
    res = supabase.table("admins").select("*").execute()
    return res.data

  
def remove_responder(telegram_id: int):
    # Actually deletes the responder from the database
    supabase.table("responders").delete().eq("telegram_id", telegram_id).execute()

def get_full_team():
    """Fetches Admins, Supervisors, and ACTIVE Responders for the Admin Dashboard."""
    # Only fetch ACTIVE responders
    responders = supabase.table("responders").select("telegram_id, name").eq("is_active", True).execute().data
    supervisors = supabase.table("supervisors").select("telegram_id, name").execute().data
    admins_db = supabase.table("admins").select("telegram_id, name").execute().data
    
    team = []
    for a in admins_db:
        team.append({"role": "👑 Admin", "id": a["telegram_id"], "name": a["name"]})
    for s in supervisors:
        team.append({"role": "👁️ Supervisor", "id": s["telegram_id"], "name": s["name"]})
    for r in responders:
        team.append({"role": "👨‍⚕️ Responder", "id": r["telegram_id"], "name": r["name"]})
        
    team.sort(key=lambda x: x["role"], reverse=True)
    return team

