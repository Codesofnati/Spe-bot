from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database as db
from config import RESPONDER_GROUP_ID
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY
import os
import csv
import io

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- CONFIGURATION ---
ADMIN_IDS = [1046920850] 

# --- TRANSLATIONS ---
TEXTS = {
    "en": {
        "choose_lang": "Please choose your language:",
        "welcome": "🇪🇹 *Welcome to Suicide Prevention Ethiopia (SPE)*\n\nThis is a safe, private space to talk about stress, depression, or any heavy feelings.\n\nYou will be connected to a trained responder. You can send text or voice messages.\n\n*Commands:*\n/help - Emergency Resources\n/stop - End current session\n/language - Change language\n\nPlease describe how you are feeling right now to begin.",
        "waiting": "⏳ Your message has been sent. Please wait for a responder to accept your case.",
        "sent_to_resp": "✅ Message sent to your responder.",
        "resp_reply": "👨‍⚕️ *Responder:*\n",
        "no_resp_avail": "⚠️ We are currently experiencing high volume. A responder will be with you shortly.",
        "first_msg_how": "Here is the user's first message. You can now send normal messages to reply. Type /close when finished.",
        "media_warning": "⚠️ I can only accept text messages and voice notes. Please type out your feelings or send a voice message.",
        "help": "📞 *Emergency Resources*\nIf you are in immediate danger, go to the nearest hospital ER or call Police: 991.\n\nMental Health Support:\nEthiopian Mental Health Association",
        "closed": "✅ This session has ended. You are not alone. Send a new message anytime to start again.",
        "case_closed_resp": "✅ You closed the case. You are now available.",
        "auto_closed_resp": "⚠️ This case was automatically closed due to 30 minutes of inactivity. You are now available."
    },
    "am": {
        "choose_lang": "እባክዎ ቋንቋዎን ይምረጡ፡",
        "welcome": "🇪🇹 *እንኳን ወደ ራስን የመግደል መከላከያ ኢትዮጵያ (SPE) በደህና መጡ!*\n\nይህ ስለ ጭንቀት፣ ድብርት ወይም ስለሌሎች ከባድ ስሜቶች ለመነጋገር ደህንነቱ የተጠበቀ እና ሚስጥራዊ ቦታ ነው።\n\nከሰለጠነ ምላሽ ሰጪ ጋር ይገናኛሉ። በጽሑፍ ወይም በድምጽ መልእክት መላክ ይችላሉ።\n\n*ትዕዛዞች፡*\n/help - የአደጋ ጊዜ እርዳታ\n/stop - ውይይቱን ለማቆም\n/language - ቋንቋ ለመቀየር\n\nእባክዎ አሁን እንዴት እንደሚሰማዎት ይግለጹልኝ።",
        "waiting": "⏳ መልእክትዎ ተልኳል። እባክዎ ምላሽ ሰጪ እስኪቀበለው ድረስ ይጠብቁ።",
        "sent_to_resp": "✅ መልእክትዎ ለምላሽ ሰጪዎ ተልኳል።",
        "resp_reply": "👨‍⚕️ *ምላሽ ሰጪ፡*\n",
        "no_resp_avail": "⚠️ አሁን በከፍተኛ ጫና ላይ ነን። ምላሽ ሰጪ በቅርቡ ያገኝዎታል።",
        "first_msg_how": "የተጠቃሚው የመጀመሪያ መልእክት ይህ ነው። አሁን በተለመደው መልእክት መመለስ ይችላሉ። ሲጨርሱ /close ይተይቡ።",
        "media_warning": "⚠️ የጽሑፍ መልእክቶችን እና የድምጽ መልእክቶችን ብቻ ነው መቀበል የምችለው። እባክዎ ስሜትዎን ይጻፉ ወይም የድምጽ መልእክት ይላኩ።",
        "help": "📞 *የአደጋ ጊዜ እርዳታ*\nአስቸኳይ አደጋ ካጋጠሞዎ በቅርብ ወደሚገኝ ሆስፒታል ይሂዱ ወይም ፖሊስን ይደውሉ፡ 991።",
        "closed": "✅ ውይይቱ ተጠናቅቋል። እርስዎ ብቻዎን አይደሉም። እንደገና ለመጀመር አዲስ መልእክት ይላኩ።",
        "case_closed_resp": "✅ ጉዳዩን ዘግተዋል። አሁን ነፃ ነዎት።",
        "auto_closed_resp": "⚠️ ይህ ጉዳይ ለ30 ደቂቃ ያህል ምላሽ ስለሌለው በራስ-ሰር ተዘግቷል።"
    }
}

# --- SEVERITY TRIAGE LOGIC ---
HIGH_RISK_WORDS = [
    "suicide", "kill myself", "end my life", "want to die", "self harm", "cut myself", "overdose", 
    "hang myself", "jump off", "no reason to live", "end it all", "take my life", "unalive",
    "ራሴን", "መግደል", "ማጥፋት", "መሞት", "ልሞት", "አልገኝም", "ራሴ ላይ ጉዳት", "ራሴን ማጥፋት", 
    "መሞት እፈልጋለሁ", "ራሴን መግደል", "ሕይወቴ ተጨርሷል", "ልሞት እፈልጋለሁ", "ብሞት ይሻለኛል",
    "rasen megdel", "memot efeligalehu", "limot efeligalehu", "rasen matifat", "algegnim",
    "rasen lemegudat", "latefa", "rasen megudat", "mot"
]

MEDIUM_RISK_WORDS = [
    "depressed", "hopeless", "can't sleep", "anxiety", "panic", "alone", "lonely", "crying", "sad", 
    "empty", "numb", "worthless", "burden", "tired of life", "giving up", "stressed", "overwhelmed", 
    "ድብርት", "ተስፋ ቆርጫለሁ", "መተኛት አልችልም", "ጭንቀት", "ብቻዬን", "አለቅሳለሁ", "ሀዘን", 
    "dibrete", "chinktet", "bechayen", "alekisalehu"
]

def assess_severity(text: str):
    if not text: return "medium"
    text_lower = text.lower()
    for word in HIGH_RISK_WORDS:
        if word in text_lower: return "high"
    for word in MEDIUM_RISK_WORDS:
        if word in text_lower: return "medium"
    return "low"

async def send_case_history(chat_id: int, case_id: str, context: ContextTypes.DEFAULT_TYPE):
    messages = supabase.table("messages").select("*").eq("case_id", case_id).order("created_at").execute().data
    if not messages: return
    await context.bot.send_message(chat_id=chat_id, text="📜 *--- Chat History (Read Only) ---*", parse_mode="Markdown")
    for msg in messages:
        time_str = msg['created_at'][11:19] 
        if msg["sender_type"] == "system":
            await context.bot.send_message(chat_id=chat_id, text=f"⚙️ *System [{time_str}]:*\n{msg['text_content']}", parse_mode="Markdown")
            continue
        sender = "👤 *User*" if msg["sender_type"] == "user" else "👨‍⚕️ *Responder*"
        if msg["content_type"] == "text":
            await context.bot.send_message(chat_id=chat_id, text=f"{sender} [{time_str}]:\n{msg['text_content']}", parse_mode="Markdown")
        elif msg["content_type"] == "voice":
            await context.bot.send_voice(chat_id=chat_id, voice=msg["file_id"], caption=f"{sender} [{time_str}] (Voice Note)", parse_mode="Markdown")
    await context.bot.send_message(chat_id=chat_id, text="✅ *--- End of History. You can now reply. ---*", parse_mode="Markdown")

# --- COMMANDS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if db.is_supervisor(user_id):
        supervisor_text = (
            "👁️ *SPE Supervisor Dashboard*\n\n"
            "You have permission to monitor active conversations for safety and quality.\n\n"
            "🛠 *Supervisor Commands:*\n"
            "`/view <case_id>` - View full history with timestamps\n"
            "`/active` - List all active cases\n"
            "`/closed` - List closed cases\n"
        )
        await update.message.reply_text(supervisor_text, parse_mode="Markdown")
        return
    
    if user_id in ADMIN_IDS or db.is_admin(user_id):
        stats = db.get_case_stats()
        leaderboard = db.get_responder_ratings()
        
        leaderboard_text = ""
        for rank, r in enumerate(leaderboard, start=1):
            stars = "⭐" * int(r['avg']) if r['avg'] > 0 else "No ratings yet"
            leaderboard_text += f"{rank}. {r['name']} ({r['id']}): {r['avg']}/5 {stars} [{r['count']} votes]\n"
            
        if not leaderboard_text:
            leaderboard_text = "No responders added yet."

        admin_text = (
            "👑 *SPE Admin Dashboard*\n\n"
            f"📊 *Case Analytics:*\n"
            f"• Today: {stats['today']}\n"
            f"• Last 7 Days: {stats['week']}\n"
            f"• Last 30 Days: {stats['month']}\n"
            f"• All Time: {stats['total']}\n\n"
            f"⭐ *Overall Avg Rating:* {stats['avg_rating']} / 5.0 ({stats['total_ratings']} total votes)\n\n"
            "🏆 *Responder Leaderboard:*\n"
            f"{leaderboard_text}\n"
            "🛠 *Admin Commands:*\n"
            "`/add_admin <id> <Name>`\n"
            "`/remove_admin <id>`\n"
            "`/list_admins`\n"
            "`/add_supervisor <id> <Name>`\n"
            "`/remove_supervisor <id>`\n"
            "`/list_supervisors`\n"
            "`/add_responder <id> <Name>`\n"
            "`/remove_responder <id>` - Remove a responder\n"
            "`/list_team` - See all staff\n"
            "`/free_responder <id>`\n"
            "`/export` - CSV Report\n"
            "`/close_all` - PANIC\n"
            "`/shutdown` - KILL BOT\n"
        )
        await update.message.reply_text(admin_text, parse_mode="Markdown")
        return

    is_responder = supabase.table("responders").select("telegram_id").eq("telegram_id", user_id).execute()
    if is_responder.data:
        active_case_id = db.get_responder_active_case(user_id)
        if active_case_id:
            status = f"🔴 *Currently handling Case #{str(active_case_id)[:8]}*"
            instructions = "You are currently talking to a user. Reply to them normally. Type `/close` when finished."
        else:
            status = "🟢 *Available (Waiting for a case)*"
            instructions = "Go to the Responder Group to see waiting cases and click 'Accept'."
        responder_text = (
            "👨‍⚕️ *Responder Dashboard*\n\n"
            f"Status: {status}\n\n"
            f"{instructions}\n\n"
            "🛠 *Responder Commands:*\n"
            "`/close` - End the current case\n"
            "`/escalate <id> <reason>` - Pass case to a specialist\n"
        )
        await update.message.reply_text(responder_text, parse_mode="Markdown")
        return

    keyboard = [[InlineKeyboardButton("English 🇬🇧", callback_data="lang_en")], [InlineKeyboardButton("አማርኛ 🇪🇹", callback_data="lang_am")]]
    await update.message.reply_text("Please choose your language / እባክዎ ቋንቋዎን ይምረጡ፡", reply_markup=InlineKeyboardMarkup(keyboard))

async def handle_language_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    await query.answer()
    lang = query.data.split("_")[1]
    db.get_or_create_user(user_id)
    db.set_user_language(user_id, lang)
    await query.message.delete()
    await context.bot.send_message(chat_id=user_id, text=TEXTS[lang]["welcome"], parse_mode="Markdown")

async def change_language_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("English 🇬🇧", callback_data="chglang_en")], [InlineKeyboardButton("አማርኛ 🇪🇹", callback_data="chglang_am")]]
    await update.message.reply_text("Please choose your new language / እባክዎ አዲስ ቋንቋዎን ይምረጡ፡", reply_markup=InlineKeyboardMarkup(keyboard))

async def handle_language_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    await query.answer()
    lang = query.data.split("_")[1]
    db.set_user_language(user_id, lang)
    confirm_text = "✅ Your language has been changed to English." if lang == "en" else "✅ ቋንቋዎ ወደ አማርኛ ተቀይሯል።"
    await query.message.delete()
    await context.bot.send_message(chat_id=user_id, text=confirm_text)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = db.get_user_language(update.effective_user.id)
    await update.message.reply_text(TEXTS[lang]["help"], parse_mode="Markdown")

async def user_stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    active_case = db.get_active_case(user_id)
    if active_case:
        keyboard = [
            [InlineKeyboardButton("I feel better now ✅", callback_data=f"reason_{active_case['id']}_better")],
            [InlineKeyboardButton("I don't want to talk much 💬", callback_data=f"reason_{active_case['id']}_talk_much")],
            [InlineKeyboardButton("I'm busy right now ⏱", callback_data=f"reason_{active_case['id']}_busy")]
        ]
        await update.message.reply_text("Before you go, can you tell us why you are ending the session?", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text("You don't have an active session.")

async def handle_close_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    parts = query.data.split("_")
    case_id, reason = parts[1], parts[2]
    
    db.set_close_reason(case_id, reason)
    db.force_close_case(case_id)
    await query.answer()
    await query.edit_message_text(text="✅ Session ended. Thank you for letting us know. Send a new message anytime to start again.")
    
    case_data = supabase.table("cases").select("responder_id").eq("id", case_id).execute()
    if case_data.data and case_data.data[0]["responder_id"]:
        try:
            await context.bot.send_message(
                chat_id=case_data.data[0]["responder_id"], 
                text=f"⚠️ The user has ended the session. Reason: *{reason.replace('_', ' ').title()}*.\nYou are now available.",
                parse_mode="Markdown"
            )
        except: pass

# --- MAIN ROUTING ---
async def handle_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sender_id = update.effective_user.id
    
    if sender_id in ADMIN_IDS or db.is_admin(sender_id):
        await update.message.reply_text("⚠️ You are an Admin. You cannot participate in user or responder chats.")
        return
        
    if db.is_supervisor(sender_id):
        await update.message.reply_text("⚠️ You are a Supervisor. You cannot participate in user or responder chats.")
        return

    is_responder = supabase.table("responders").select("telegram_id").eq("telegram_id", sender_id).execute()
    if is_responder.data:
        await handle_responder_action(update, context)
    else:
        await handle_user_action(update, context)

async def handle_user_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db.get_or_create_user(user_id)
    lang = db.get_user_language(user_id)
    active_case = db.get_active_case(user_id)
    
    if not active_case:
        severity = assess_severity(update.message.text) if update.message.text else "medium"
        new_case = db.create_unassigned_case(user_id, severity)
        case_id = new_case['id']
        
        if update.message.text:
            db.save_message(case_id, "user", text_content=update.message.text)
            user_message = update.message.text
        else:
            db.save_message(case_id, "user", file_id=update.message.voice.file_id, content_type="voice")
            user_message = "🎤 Voice Message"
        
        keyboard = [[InlineKeyboardButton("🟢 Accept Case", callback_data=f"accept_{case_id}")]]
        sev_display = f"🔴 {severity.upper()}" if severity == "high" else f"🟡 {severity.upper()}"
        
        await context.bot.send_message(
            chat_id=RESPONDER_GROUP_ID,
            text=f"🚨 *New Case #{str(case_id)[:8]}*\nSeverity: {sev_display}\n\n💬 *User says:*\n\"{user_message}\"\n\nClick to accept.",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
        )
        await update.message.reply_text(TEXTS[lang]["waiting"])
        return

    case_id = active_case['id']
    responder_id = active_case['responder_id']
    
    if update.message.text:
        db.save_message(case_id, "user", text_content=update.message.text)
        await context.bot.send_message(chat_id=responder_id, text=f"📩 *User:*\n{update.message.text}", parse_mode="Markdown")
        await update.message.reply_text(TEXTS[lang]["sent_to_resp"])
    elif update.message.voice:
        db.save_message(case_id, "user", file_id=update.message.voice.file_id, content_type="voice")
        await context.bot.send_voice(chat_id=responder_id, voice=update.message.voice.file_id, caption="🎤 *Voice from User*", parse_mode="Markdown")
        await update.message.reply_text(TEXTS[lang]["sent_to_resp"])

async def handle_accept_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    responder_id = query.from_user.id
    responder_name = query.from_user.first_name
    
    if responder_id in ADMIN_IDS or db.is_admin(responder_id):
        await query.answer("❌ Admins cannot accept cases.", show_alert=True)
        return
    if db.is_supervisor(responder_id):
        await query.answer("❌ Supervisors cannot accept cases.", show_alert=True)
        return

    if not supabase.table("responders").select("telegram_id").eq("telegram_id", responder_id).execute().data:
        await query.answer("❌ Not a responder.", show_alert=True)
        return
        
    if db.get_responder_active_case(responder_id):
        await query.answer("⚠️ You must type /close to finish your current case first.", show_alert=True)
        return

    case_id = query.data.split("accept_")[1]
    if supabase.table("cases").select("status").eq("id", case_id).execute().data[0]["status"] == "assigned":
        await query.answer("⚠️ Too late!", show_alert=True)
        return

    await query.answer("✅ Case Accepted!")
    db.assign_responder_to_case(case_id, responder_id)
    
    await query.edit_message_text(text=query.message.text + f"\n\n✅ *Accepted by {responder_name}*", parse_mode="Markdown")
    
    await context.bot.send_message(
        chat_id=responder_id, 
        text=f"✅ *You have accepted Case #{str(case_id)[:8]}.*\nHere is the conversation history. You can reply directly in this chat.\nType `/close` when finished.", 
        parse_mode="Markdown"
    )
    await send_case_history(responder_id, case_id, context)

async def handle_close_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    responder_id = update.effective_user.id
    active_case_id = db.get_responder_active_case(responder_id)
    if not active_case_id:
        await update.message.reply_text("No active case.")
        return
    
    case_data = supabase.table("cases").select("user_id").eq("id", active_case_id).execute()
    if case_data.data:
        user_id = case_data.data[0]["user_id"]
        user_lang = db.get_user_language(user_id)
        db.close_responder_case(responder_id, active_case_id)
        await update.message.reply_text(TEXTS['en']["case_closed_resp"])
        
        keyboard = [
            [InlineKeyboardButton("1 ⭐", callback_data=f"rate_{active_case_id}_1"), InlineKeyboardButton("2 ⭐", callback_data=f"rate_{active_case_id}_2"), InlineKeyboardButton("3 ⭐", callback_data=f"rate_{active_case_id}_3"), InlineKeyboardButton("4 ⭐", callback_data=f"rate_{active_case_id}_4"), InlineKeyboardButton("5 ⭐", callback_data=f"rate_{active_case_id}_5")],
            [InlineKeyboardButton("I don't want to talk much 💬", callback_data=f"reason_{active_case_id}_talk_much")]
        ]
        try:
            await context.bot.send_message(
                chat_id=user_id, 
                text=TEXTS[user_lang]["closed"] + "\n\nPlease rate your responder:", 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Could not notify user {user_id}: {e}")
    else:
        db.close_responder_case(responder_id, active_case_id)
        await update.message.reply_text(TEXTS['en']["case_closed_resp"])

async def handle_responder_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    responder_id = update.effective_user.id
    active_case_id = db.get_responder_active_case(responder_id)
    if not active_case_id:
        await update.message.reply_text("Accept a case first.")
        return
    case_data = supabase.table("cases").select("user_id").eq("id", active_case_id).execute()
    if not case_data.data: return
    user_id = case_data.data[0]["user_id"]
    user_lang = db.get_user_language(user_id)
    
    if update.message.text:
        db.save_message(active_case_id, "responder", text_content=update.message.text)
        try:
            await context.bot.send_message(chat_id=user_id, text=f"{TEXTS[user_lang]['resp_reply']}{update.message.text}", parse_mode="Markdown")
        except Exception as e:
            print(f"Failed to send message to user: {e}")
            await update.message.reply_text("⚠️ Network error. Please try sending your message again.")
    elif update.message.voice:
        db.save_message(active_case_id, "responder", file_id=update.message.voice.file_id, content_type="voice")
        try:
            await context.bot.send_voice(chat_id=user_id, voice=update.message.voice.file_id, caption="👨‍⚕️ *Responder Voice Message*", parse_mode="Markdown")
        except Exception as e:
            print(f"Failed to send voice to user: {e}")
            await update.message.reply_text("⚠️ Network error. Please try sending your voice message again.")

async def handle_unsupported_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = db.get_user_language(update.effective_user.id)
    await update.message.reply_text(TEXTS[lang]["media_warning"])

# --- BACKGROUND JOBS ---
async def check_high_risk_timeout(context: ContextTypes.DEFAULT_TYPE):
    try:
        # 1. Get unaccepted high-risk cases older than 4 minutes
        unaccepted = db.get_unaccepted_high_risk_cases(minutes=5) 
        
        for case in unaccepted:
            # 2. Only send the alert if we haven't alerted for this case yet
            if not case.get("alerted_high_risk"):
                try:
                    await context.bot.send_message(
                        chat_id=RESPONDER_GROUP_ID, 
                        text=f"🔴 *EMERGENCY: High-Risk Case #{str(case['id'])[:8]} is still waiting!* Please click accept immediately.", 
                        parse_mode="Markdown"
                    )
                    # 3. Mark this case as alerted so we don't send it again
                    supabase.table("cases").update({"alerted_high_risk": True}).eq("id", case['id']).execute()
                except Exception as e:
                    print(f"Failed to send alert: {e}")
                    
    except Exception as e: 
        print(f"Database offline during high risk check: {e}")
async def check_abandoned_cases(context: ContextTypes.DEFAULT_TYPE):
    try:
        abandoned = db.get_abandoned_cases(minutes=30)
        for case in abandoned:
            try:
                db.force_close_case(case['id'])
                await context.bot.send_message(chat_id=case['responder_id'], text=TEXTS['en']["auto_closed_resp"])
                user_lang = db.get_user_language(case['user_id'])
                await context.bot.send_message(chat_id=case['user_id'], text=TEXTS[user_lang]["closed"])
            except: pass
    except Exception as e: print(f"Database offline during abandoned case check: {e}")

async def check_silent_responders(context: ContextTypes.DEFAULT_TYPE):
    try:
        # Changed to minutes=3
        silent_cases = db.get_unanswered_user_messages(minutes=3) 
        
        for case in silent_cases:
            case_id, responder_id = case["id"], case["responder_id"]
            db.close_responder_case(responder_id, case_id)
            supabase.table("cases").update({"status": "open", "responder_id": None}).eq("id", case_id).execute()
            last_msg = supabase.table("messages").select("text_content, content_type").eq("case_id", case_id).order("created_at", desc=True).limit(1).execute().data[0]
            msg_preview = last_msg["text_content"] if last_msg["content_type"] == "text" else "🎤 Voice Message"
            sev_display = f"🔴 {case['severity'].upper()}" if case['severity'] == "high" else f"🟡 {case['severity'].upper()}"
            
            try:
                await context.bot.send_message(
                    chat_id=responder_id, 
                    text="⚠️ *Case Automatically Revoked:* You did not reply to the user within 3 minutes. The case has been returned to the group.", 
                    parse_mode="Markdown"
                )
            except: pass
                
            keyboard = [[InlineKeyboardButton("🟢 Accept Case", callback_data=f"accept_{case_id}")]]
            await context.bot.send_message(
                chat_id=RESPONDER_GROUP_ID,
                text=f"⚠️ *RE-OPENED CASE #{str(case_id)[:8]}*\nThe previous responder did not reply within 3 minutes.\n\nSeverity: {sev_display}\n💬 *User says:*\n\"{msg_preview}\"\n\nClick to accept this case.",
                reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
            )
    except Exception as e: 
        print(f"Silent responder check error: {e}") 
# --- SUPERVISOR COMMANDS ---
async def supervisor_view_active(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not db.is_supervisor(update.effective_user.id): return    
    res = supabase.table("cases").select("id, severity, user_id, responder_id").eq("status", "assigned").execute()
    if not res.data:
        await update.message.reply_text("No active cases right now.")
        return
    text = "🚨 *Active Cases:*\n\n"
    for case in res.data:
        text += f"• Case `#{str(case['id'])[:8]}` | Severity: {case['severity'].upper()}\n  Responder: `{case['responder_id']}`\n  To view: `/view {str(case['id'])[:8]}`\n\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def supervisor_view_case(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not db.is_supervisor(update.effective_user.id): return    
    try:
        case_prefix = context.args[0].replace("#", "").strip()
        res = supabase.table("cases").select("id").order("created_at", desc=True).limit(50).execute()
        found_case_id = next((c["id"] for c in res.data if str(c["id"]).startswith(case_prefix)), None)
        if not found_case_id:
            await update.message.reply_text("❌ Case not found. Make sure you typed the first 8 characters correctly.")
            return
        await update.message.reply_text(f"🕵️ *Pulling history for Case #{case_prefix}...*", parse_mode="Markdown")
        await send_case_history(update.effective_user.id, found_case_id, context)
    except IndexError:
        await update.message.reply_text("Usage: `/view <case_id_prefix>`\nExample: `/view a1b2c3d4`", parse_mode="Markdown")

async def supervisor_list_closed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not db.is_supervisor(update.effective_user.id): return    
    page = int(context.args[0]) - 1 if context.args and context.args[0].isdigit() else 0
    cases, total_count = db.get_closed_cases(page=page, limit=5)
    if not cases and page == 0:
        await update.message.reply_text("No closed cases found.")
        return
    text = f"📁 *Closed Cases (Page {page + 1} of {((total_count - 1) // 5) + 1})*\n\n"
    for case in cases:
        raw_reason = case.get('close_reason') or 'Unknown'
        reason = raw_reason.replace('_', ' ').title()        
        text += f"• Case `#{str(case['id'])[:8]}`\n  Severity: {case['severity'].upper()}\n  Reason: {reason}\n  To view: `/view {str(case['id'])[:8]}`\n\n"
    keyboard = []
    if page > 0: keyboard.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"closedpage_{page - 1}"))
    if (page + 1) * 5 < total_count: keyboard.append(InlineKeyboardButton("Next ➡️", callback_data=f"closedpage_{page + 1}"))
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup([keyboard]) if keyboard else None, parse_mode="Markdown")

async def handle_closed_pagination(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not db.is_supervisor(query.from_user.id): return
    page = int(query.data.split("_")[1])
    cases, total_count = db.get_closed_cases(page=page, limit=5)
    text = f"📁 *Closed Cases (Page {page + 1} of {((total_count - 1) // 5) + 1})*\n\n"
    for case in cases:
        raw_reason = case.get('close_reason') or 'Unknown'
        reason = raw_reason.replace('_', ' ').title()        
        text += f"• Case `#{str(case['id'])[:8]}`\n  Severity: {case['severity'].upper()}\n  Reason: {reason}\n  To view: `/view {str(case['id'])[:8]}`\n\n"
    keyboard = []
    if page > 0: keyboard.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"closedpage_{page - 1}"))
    if (page + 1) * 5 < total_count: keyboard.append(InlineKeyboardButton("Next ➡️", callback_data=f"closedpage_{page + 1}"))
    try: await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup([keyboard]) if keyboard else None, parse_mode="Markdown")
    except: pass

# --- ADMIN COMMANDS ---
async def admin_add_new_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        new_id, name = int(context.args[0]), " ".join(context.args[1:])
        
        if db.is_admin(new_id) or new_id in ADMIN_IDS:
            await update.message.reply_text("❌ This user is already an Admin.")
            return
            
        is_responder = supabase.table("responders").select("telegram_id").eq("telegram_id", new_id).execute()
        if is_responder.data:
            await update.message.reply_text("❌ This user is a Responder. They cannot be an Admin.")
            return

        if db.is_supervisor(new_id):
            await update.message.reply_text("❌ This user is a Supervisor. They cannot be an Admin.")
            return

        db.add_admin(new_id, name, update.effective_user.id)
        await update.message.reply_text(f"✅ Added Admin {name} ({new_id}).")
    except: await update.message.reply_text("Usage: /add_admin <telegram_id> <Name>")

async def admin_remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        target_id = int(context.args[0])
        if target_id in ADMIN_IDS:
            await update.message.reply_text("❌ Cannot remove the Super Admin.")
            return
        db.remove_admin(target_id)
        await update.message.reply_text(f"✅ Removed Admin {target_id}.")
    except: await update.message.reply_text("Usage: /remove_admin <telegram_id>")

async def admin_list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    admins = db.get_all_admins()
    text = "👑 *Admins:*\n" + "".join([f"• {a['name']} (`{a['telegram_id']}`)\n" for a in admins])
    await update.message.reply_text(text, parse_mode="Markdown")

async def admin_add_responder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        new_id, name = int(context.args[0]), " ".join(context.args[1:])
        if new_id in ADMIN_IDS or db.is_admin(new_id):
            await update.message.reply_text("❌ Cannot add an Admin as a Responder.")
            return
        if db.is_supervisor(new_id):
            await update.message.reply_text("❌ This user is already a Supervisor. They cannot be a Responder.")
            return
        db.add_responder(new_id, name)
        await update.message.reply_text(f"✅ Added responder {name} ({new_id}).")
    except: await update.message.reply_text("Usage: /add_responder <telegram_id> <Name>")
async def admin_remove_responder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        target_id = int(context.args[0])

        # Check the responder exists
        resp = supabase.table("responders").select("name, active_case_id").eq("telegram_id", target_id).execute()
        if not resp.data:
            await update.message.reply_text("❌ No responder found with that Telegram ID.")
            return

        # Prevent removal while they have an active case
        if resp.data[0].get("active_case_id"):
            await update.message.reply_text(
                "⚠️ This responder has an active case. Use `/free_responder " + str(target_id) + "` first, then remove them.",
                parse_mode="Markdown"
            )
            return

        name = resp.data[0].get("name", str(target_id))
        db.remove_responder(target_id)
        await update.message.reply_text(f"✅ Removed responder {name} (`{target_id}`).", parse_mode="Markdown")

        # Optionally notify the removed responder
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="⚠️ You have been removed from the SPE responder team by an Admin."
            )
        except Exception:
            pass

    except (IndexError, ValueError):
        await update.message.reply_text("Usage: `/remove_responder <telegram_id>`", parse_mode="Markdown")
async def admin_add_supervisor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        new_id, name = int(context.args[0]), " ".join(context.args[1:])
        if new_id in ADMIN_IDS or db.is_admin(new_id):
            await update.message.reply_text("❌ Cannot add an Admin as a Supervisor.")
            return
        if supabase.table("responders").select("telegram_id").eq("telegram_id", new_id).execute().data:
            await update.message.reply_text("❌ This user is a Responder. They cannot be a Supervisor.")
            return
        db.add_supervisor(new_id, name, update.effective_user.id)
        await update.message.reply_text(f"✅ Added supervisor {name} ({new_id}).")
    except: await update.message.reply_text("Usage: /add_supervisor <telegram_id> <Name>")

async def admin_remove_supervisor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        target_id = int(context.args[0])
        db.remove_supervisor(target_id)
        await update.message.reply_text(f"✅ Removed supervisor {target_id}.")
    except: await update.message.reply_text("Usage: /remove_supervisor <telegram_id>")

async def admin_list_supervisors(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    sups = db.get_all_supervisors()
    if not sups:
        await update.message.reply_text("No supervisors added yet.")
        return
    text = "👁️ *Supervisors:*\n" + "".join([f"• {s['name']} (`{s['telegram_id']}`)\n" for s in sups])
    await update.message.reply_text(text, parse_mode="Markdown")

async def admin_list_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    
    page = int(context.args[0]) - 1 if context.args and context.args[0].isdigit() else 0
    team = db.get_full_team()
    
    if not team:
        await update.message.reply_text("No team members found.")
        return

    limit = 10
    start = page * limit
    end = start + limit
    page_items = team[start:end]
    
    text = f"👥 *SPE Team List (Page {page + 1} of {((len(team) - 1) // limit) + 1})*\n\n"
    for member in page_items:
        text += f"{member['role']}: {member['name']} (`{member['id']}`)\n"
        
    keyboard = []
    if page > 0:
        keyboard.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"team_{page - 1}"))
    if end < len(team):
        keyboard.append(InlineKeyboardButton("Next ➡️", callback_data=f"team_{page + 1}"))
        
    reply_markup = InlineKeyboardMarkup([keyboard]) if keyboard else None
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")

async def handle_team_pagination(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.from_user.id not in ADMIN_IDS and not db.is_admin(query.from_user.id): return
    
    page = int(query.data.split("_")[1])
    team = db.get_full_team()
    limit = 10
    start = page * limit
    end = start + limit
    page_items = team[start:end]
    
    text = f"👥 *SPE Team List (Page {page + 1} of {((len(team) - 1) // limit) + 1})*\n\n"
    for member in page_items:
        text += f"{member['role']}: {member['name']} (`{member['id']}`)\n"
        
    keyboard = []
    if page > 0:
        keyboard.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"team_{page - 1}"))
    if end < len(team):
        keyboard.append(InlineKeyboardButton("Next ➡️", callback_data=f"team_{page + 1}"))
        
    reply_markup = InlineKeyboardMarkup([keyboard]) if keyboard else None
    try:
        await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")
    except: pass

async def admin_force_close(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        case_id_prefix = context.args[0]
        res = supabase.table("cases").select("id").eq("status", "assigned").execute()
        for case in res.data:
            if str(case['id']).startswith(case_id_prefix):
                db.force_close_case(case['id'])
                await update.message.reply_text(f"✅ Force closed case #{case_id_prefix}")
                return
        await update.message.reply_text("Case not found.")
    except: await update.message.reply_text("Usage: /forceclose <case_prefix>")

async def admin_free_responder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    try:
        responder_id = int(context.args[0])
        active_case_id = db.get_responder_active_case(responder_id)
        if not active_case_id:
            await update.message.reply_text("That responder does not have an active case.")
            return
        db.force_close_case(active_case_id)
        await update.message.reply_text(f"✅ Force closed the case for responder {responder_id}. They are now available.")
        try: await context.bot.send_message(chat_id=responder_id, text="⚠️ An Admin has manually ended your active case.")
        except: pass
    except: await update.message.reply_text("Usage: /free_responder <responder_telegram_id>")

async def admin_close_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    res = supabase.table("cases").select("id").eq("status", "assigned").execute()
    if not res.data:
        await update.message.reply_text("There are no active cases right now.")
        return
    count = 0
    for case in res.data:
        db.force_close_case(case['id'])
        count += 1
    await update.message.reply_text(f"🚨 PANIC BUTTON: Force closed {count} active cases. All responders are now free.")

async def handle_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    parts = query.data.split("_")
    case_id, score = parts[1], int(parts[2])
    
    case_data = supabase.table("cases").select("responder_id").eq("id", case_id).execute()
    if not case_data.data:
        try: await query.answer("Error finding case.")
        except: pass
        return
        
    responder_id = case_data.data[0]["responder_id"]
    db.save_rating(case_id, responder_id, user_id, score)
    lang = db.get_user_language(user_id)
    thank_you = "Thank you for your feedback! ⭐" if lang == "en" else "ስለ አስተያየትዎ እናመሰግናለን! ⭐"
    
    try:
        await query.answer(thank_you, show_alert=False)
        await query.edit_message_text(text=f"✅ Session ended.\n\n{thank_you}", parse_mode="Markdown")
    except Exception as e: print(f"Message update skipped: {e}")
    
    resp_data = supabase.table("responders").select("name").eq("telegram_id", responder_id).execute()
    resp_name = resp_data.data[0]["name"] if resp_data.data else responder_id
    admin_alert = f"📩 *New Case Rating Received!*\n\n• Case ID: `#{case_id[:8]}`\n• Responder: {resp_name} (`{responder_id}`)\n• Rating: {score}/5 ⭐"
    
    all_admins = set(ADMIN_IDS + [a["telegram_id"] for a in db.get_all_admins()])
    for admin_id in all_admins:
        try: await context.bot.send_message(chat_id=admin_id, text=admin_alert, parse_mode="Markdown")
        except: pass

async def admin_shutdown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    await update.message.reply_text("🛑 *SHUTTING DOWN:* The bot is now offline.", parse_mode="Markdown")
    os.kill(os.getpid(), 9)

async def admin_export_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS and not db.is_admin(update.effective_user.id): return
    await update.message.reply_text("⏳ Generating CSV report... Please wait.")
    try:
        cases = db.get_all_cases_for_export()
        if not cases:
            await update.message.reply_text("No data to export yet.")
            return
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Case ID", "User ID", "Responder ID", "Severity", "Status", "Close Reason", "Rating", "Created At"])
        for case in cases:
            writer.writerow([case.get("id", ""), case.get("user_id", ""), case.get("responder_id", ""), case.get("severity", ""), case.get("status", ""), case.get("close_reason", ""), case.get("rating", ""), case.get("created_at", "")])
        output.seek(0)
        await context.bot.send_document(chat_id=update.effective_user.id, document=output, filename="SPE_Analytics_Report.csv", caption="📊 Here is your full analytics export.")
    except Exception as e:
        print(f"Export error: {e}")
        await update.message.reply_text("⚠️ An error occurred while generating the report.")

async def handle_escalate_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    responder_id = update.effective_user.id
    active_case_id = db.get_responder_active_case(responder_id)
    if not active_case_id:
        await update.message.reply_text("You don't have an active case to escalate.")
        return
    if len(context.args) < 1:
        await update.message.reply_text("Usage: `/escalate <responder_id> <reason>`", parse_mode="Markdown")
        return

    target_responder, reason = context.args[0].replace("@", ""), " ".join(context.args[1:]) if len(context.args) > 1 else "No reason provided"
    target_name = target_responder
    try:
        target_id_int = int(target_responder)
        name_res = supabase.table("responders").select("name").eq("telegram_id", target_id_int).execute()
        if name_res.data: target_name = f"{name_res.data[0]['name']} (`{target_responder}`)"
    except: pass
    
    db.save_message(active_case_id, "system", text_content=f"🚨 ESCALATED by responder. Reason: {reason}")
    db.close_responder_case(responder_id, active_case_id)
    supabase.table("cases").update({"status": "open", "responder_id": None, "severity": "high"}).eq("id", active_case_id).execute()
    
    await update.message.reply_text(f"✅ Case #{str(active_case_id)[:8]} has been escalated to {target_name}.", parse_mode="Markdown")
    
    keyboard = [[InlineKeyboardButton("🟢 Accept Escalated Case", callback_data=f"accept_{active_case_id}")]]
    await context.bot.send_message(
        chat_id=RESPONDER_GROUP_ID,
        text=f"🚨 *ESCALATED CASE #{str(active_case_id)[:8]}*\n\nTarget Responder: {target_name}\nReason: {reason}\n\nClick the button below to take over this case.",
        reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )
    