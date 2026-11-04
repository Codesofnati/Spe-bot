from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from config import TELEGRAM_TOKEN
import handlers
import telegram
import traceback

async def error_handler(update: object, context: telegram.ext.ContextTypes.DEFAULT_TYPE) -> None:
    """Log the error and send a telegram message to notify the developer."""
    # Ignore network errors so the bot doesn't crash
    if isinstance(context.error, telegram.error.NetworkError):
        print(f"Network error occurred: {context.error}")
        return
        
    # Log other errors
    print(f"Update {update} caused error {context.error}")
    traceback.print_exception(type(context.error), context.error, context.error.__traceback__)

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    # Register the global error handler
    app.add_error_handler(error_handler)

    # Commands
    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("help", handlers.help_command))
    app.add_handler(CommandHandler("stop", handlers.user_stop_command))
    app.add_handler(CommandHandler("close", handlers.handle_close_command))
    app.add_handler(CommandHandler("language", handlers.change_language_command))
    app.add_handler(CommandHandler("escalate", handlers.handle_escalate_command)) # <-- NEW

    # Admin Commands
    app.add_handler(CommandHandler("add_admin", handlers.admin_add_new_admin))
    app.add_handler(CommandHandler("remove_admin", handlers.admin_remove_admin))
    app.add_handler(CommandHandler("list_admins", handlers.admin_list_admins))
    app.add_handler(CommandHandler("add_responder", handlers.admin_add_responder))
    app.add_handler(CommandHandler("list_team", handlers.admin_list_team))
    app.add_handler(CommandHandler("add_supervisor", handlers.admin_add_supervisor)) # <-- NEW
    app.add_handler(CommandHandler("remove_supervisor", handlers.admin_remove_supervisor)) # <-- NEW
    app.add_handler(CommandHandler("list_supervisors", handlers.admin_list_supervisors)) # <-- NEW
    app.add_handler(CommandHandler("forceclose", handlers.admin_force_close))
    app.add_handler(CommandHandler("free_responder", handlers.admin_free_responder))
    app.add_handler(CommandHandler("close_all", handlers.admin_close_all))
    app.add_handler(CommandHandler("shutdown", handlers.admin_shutdown)) # <-- NEW
    app.add_handler(CommandHandler("export", handlers.admin_export_data)) # <-- NEW
    
    # Supervisor Commands
    app.add_handler(CommandHandler("active", handlers.supervisor_view_active))
    app.add_handler(CommandHandler("view", handlers.supervisor_view_case))
    app.add_handler(CommandHandler("closed", handlers.supervisor_list_closed)) # <-- NEW


    # Button Callbacks
    app.add_handler(CallbackQueryHandler(handlers.handle_language_selection, pattern="^lang_"))
    app.add_handler(CallbackQueryHandler(handlers.handle_language_change, pattern="^chglang_")) # <-- NEW
    app.add_handler(CallbackQueryHandler(handlers.handle_accept_button, pattern="^accept_"))
    app.add_handler(CallbackQueryHandler(handlers.handle_rating, pattern="^rate_"))
    app.add_handler(CallbackQueryHandler(handlers.handle_close_reason, pattern="^reason_")) # <-- NEW
    app.add_handler(CallbackQueryHandler(handlers.handle_closed_pagination, pattern="^closedpage_")) # <-- NEW
    app.add_handler(CallbackQueryHandler(handlers.handle_team_pagination, pattern="^team_"))
    
    # Messages
    app.add_handler(MessageHandler((filters.TEXT | filters.VOICE) & (~filters.COMMAND), handlers.handle_incoming_message))
    app.add_handler(MessageHandler(filters.PHOTO | filters.VIDEO | filters.Document.ALL | filters.Sticker.ALL | filters.AUDIO, handlers.handle_unsupported_media))

    # --- BACKGROUND JOBS (The Timers) ---
    job_queue = app.job_queue
    job_queue.run_repeating(handlers.check_high_risk_timeout, interval=60, first=60)
    job_queue.run_repeating(handlers.check_abandoned_cases, interval=300, first=300)
    job_queue.run_repeating(handlers.check_silent_responders, interval=60, first=60)

    print("SPE Bot is running with background safety timers...")
    app.run_polling()

if __name__ == "__main__":
    main()