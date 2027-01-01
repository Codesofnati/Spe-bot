import os
import traceback
from contextlib import asynccontextmanager
import telegram
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
import uvicorn

from config import TELEGRAM_TOKEN
import handlers

# Render injects PORT; fallback for local testing
PORT = int(os.environ.get("PORT", 8080))

# Public URL of your Render Web Service, e.g. https://spe-bot.onrender.com
# Set this in Render's Environment variables (no trailing slash)
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "").rstrip("/")
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "spe-bot-secret")


async def error_handler(update: object, context: telegram.ext.ContextTypes.DEFAULT_TYPE) -> None:
    if isinstance(context.error, telegram.error.NetworkError):
        print(f"Network error occurred: {context.error}")
        return
    print(f"Update {update} caused error {context.error}")
    traceback.print_exception(type(context.error), context.error, context.error.__traceback__)


# Build the PTB application once at module level
application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
application.add_error_handler(error_handler)

# Commands
application.add_handler(CommandHandler("start", handlers.start))
application.add_handler(CommandHandler("help", handlers.help_command))
application.add_handler(CommandHandler("stop", handlers.user_stop_command))
application.add_handler(CommandHandler("close", handlers.handle_close_command))
application.add_handler(CommandHandler("language", handlers.change_language_command))
application.add_handler(CommandHandler("escalate", handlers.handle_escalate_command))

# Admin Commands
application.add_handler(CommandHandler("add_admin", handlers.admin_add_new_admin))
application.add_handler(CommandHandler("remove_admin", handlers.admin_remove_admin))
application.add_handler(CommandHandler("list_admins", handlers.admin_list_admins))
application.add_handler(CommandHandler("add_responder", handlers.admin_add_responder))
application.add_handler(CommandHandler("remove_responder", handlers.admin_remove_responder))
application.add_handler(CommandHandler("list_team", handlers.admin_list_team))
application.add_handler(CommandHandler("add_supervisor", handlers.admin_add_supervisor))
application.add_handler(CommandHandler("remove_supervisor", handlers.admin_remove_supervisor))
application.add_handler(CommandHandler("list_supervisors", handlers.admin_list_supervisors))
application.add_handler(CommandHandler("forceclose", handlers.admin_force_close))
application.add_handler(CommandHandler("free_responder", handlers.admin_free_responder))
application.add_handler(CommandHandler("close_all", handlers.admin_close_all))
application.add_handler(CommandHandler("shutdown", handlers.admin_shutdown))
application.add_handler(CommandHandler("export", handlers.admin_export_data))

# Supervisor Commands
application.add_handler(CommandHandler("active", handlers.supervisor_view_active))
application.add_handler(CommandHandler("view", handlers.supervisor_view_case))
application.add_handler(CommandHandler("closed", handlers.supervisor_list_closed))

# Button Callbacks
application.add_handler(CallbackQueryHandler(handlers.handle_language_selection, pattern="^lang_"))
application.add_handler(CallbackQueryHandler(handlers.handle_language_change, pattern="^chglang_"))
application.add_handler(CallbackQueryHandler(handlers.handle_accept_button, pattern="^accept_"))
application.add_handler(CallbackQueryHandler(handlers.handle_rating, pattern="^rate_"))
application.add_handler(CallbackQueryHandler(handlers.handle_close_reason, pattern="^reason_"))
application.add_handler(CallbackQueryHandler(handlers.handle_closed_pagination, pattern="^closedpage_"))
application.add_handler(CallbackQueryHandler(handlers.handle_team_pagination, pattern="^team_"))

# Messages
application.add_handler(
    MessageHandler((filters.TEXT | filters.VOICE) & (~filters.COMMAND), handlers.handle_incoming_message)
)
application.add_handler(
    MessageHandler(
        filters.PHOTO | filters.VIDEO | filters.Document.ALL | filters.Sticker.ALL | filters.AUDIO,
        handlers.handle_unsupported_media,
    )
)


async def healthcheck(request):
    return PlainTextResponse("ok")


async def webhook(request):
    # Let PTB process the incoming Telegram update
    data = await request.json()
    update = telegram.Update.de_json(data, application.bot)
    await application.process_update(update)
    return PlainTextResponse("ok")


routes = [
    Route("/healthcheck", healthcheck, methods=["GET"]),
    Route(WEBHOOK_PATH, webhook, methods=["POST"]),
]


@asynccontextmanager
async def lifespan(app):
    # ===== Startup =====
    await application.initialize()
    await application.start()

    if WEBHOOK_URL:
        await application.bot.set_webhook(
            url=f"{WEBHOOK_URL}{WEBHOOK_PATH}",
            secret_token=WEBHOOK_SECRET,
            allowed_updates=telegram.Update.ALL_TYPES,
        )
        print(f"Webhook set to {WEBHOOK_URL}{WEBHOOK_PATH}")
    else:
        print("WARNING: WEBHOOK_URL is not set. Telegram will not send updates!")

    job_queue = application.job_queue
    job_queue.run_repeating(handlers.check_high_risk_timeout, interval=60, first=60)
    job_queue.run_repeating(handlers.check_abandoned_cases, interval=300, first=300)
    job_queue.run_repeating(handlers.check_silent_responders, interval=60, first=60)
    print("SPE Bot is running in webhook mode with background safety timers...")

    yield  # <-- Server runs here

    # ===== Shutdown =====
    await application.stop()
    await application.shutdown()


starlette_app = Starlette(routes=routes, lifespan=lifespan)


if __name__ == "__main__":
    uvicorn.run(starlette_app, host="0.0.0.0", port=PORT)