import json
import aioredis
import asyncio
from .service.chatbot import FilterChatBot

from channels.generic.websocket import AsyncWebsocketConsumer
from sentry_sdk import capture_exception

# REDIS_URL = "redis://localhost:6379"

class CredentialConsumer(AsyncWebsocketConsumer):
    chatbot = None
    async def connect(self):
        self.chatbot = FilterChatBot()
        await self.accept()
        await self.send(text_data=json.dumps({"text": "WebSocket connection established"}))

    async def disconnect(self, close_code):
        pass

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            username = data.get("username", "anonymous")
            message = data.get("message") or data.get("query")
            current_session = data.get("current_session", "default_session")
            dest_channel = data.get("dest_channel") or (",".join(data.get("channels", [])))
            data_source = data.get("data_source") or {"sources": data.get("dataSources", [])}
            # redis = await aioredis.from_url(REDIS_URL)
            if not all([username, message, current_session, dest_channel, data_source]):
                
                return await self.send(text_data=json.dumps({
                    "status": "error",
                    "text": "Missing required fields"
                }))
            response = self.chatbot.predict_response(message)
            if response:
                await self.send(text_data=json.dumps({
                    "status": "success",
                    "text": response
                }))
            else:
                # await redis.hmset(user_key, user_data)
                # await redis.expire(user_key, 3600)
                # await redis.close()
                try:
                    sources = data_source.get('sources', [])
                    if "GTM" in sources:
                        await self.trigger_gtm_api_call(username, current_session, data_source)
                    if "Shopify" in sources:
                        await self.trigger_shopify_api_call(username, current_session, data_source)
                    if "Facebook" in sources:
                        await self.trigger_facebook_api_call(username, current_session, data_source)
                except Exception as e:
                    print(e)
                    sentry_sdk(e)
                await self.send(text_data=json.dumps({
                    "status": "success",
                    "text": "Generating your campaign!! Please wait for a while... 😊"
                }))

        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                "status": "error",
                "text": "Invalid JSON"
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({
                "status": "error",
                "text": str(e)
            }))

    async def trigger_gtm_api_call(self, username, current_session, data_source):
        try:
            print("Triggering GTM API call")
        except Exception as e:
            capture_exception(e)
    
    async def trigger_shopify_api_call(self, username, current_session, data_source):
        try:
            print("Triggering Shopify API call")
        except Exception as e:
            capture_exception(e)
    
    async def trigger_facebook_api_call(self, username, current_session, data_source):
        try:
            print("Triggering Facebook API call")
        except Exception as e:
            capture_exception(e)