from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import asyncio
import json
import os
from dotenv import load_dotenv
from browser_agent import BrowserAgent

load_dotenv()

app = FastAPI(title="Autonomous Browser Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TaskRequest(BaseModel):
    task: str
    url: Optional[str] = None
    use_ai: bool = True

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        try:
            await websocket.accept()
            self.active_connections.append(websocket)
            print(f"✅ WebSocket accepted. Total: {len(self.active_connections)}")
        except Exception as e:
            print(f"❌ Error accepting WebSocket: {e}")
            raise

    def disconnect(self, websocket: WebSocket):
        try:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
                print(f"✅ WebSocket removed. Remaining: {len(self.active_connections)}")
        except Exception as e:
            print(f"⚠️ Error removing WebSocket: {e}")

    async def broadcast(self, message: dict):
        disconnected = []
        for connection in list(self.active_connections):  # Use list copy to avoid modification during iteration
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"⚠️ WebSocket send error: {e}")
                disconnected.append(connection)
        
        # Remove disconnected connections
        for conn in disconnected:
            try:
                if conn in self.active_connections:
                    self.active_connections.remove(conn)
            except Exception as e:
                print(f"⚠️ Error removing disconnected connection: {e}")

manager = ConnectionManager()

@app.get("/")
async def root():
    return {"message": "Autonomous Browser Agent API"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print(f"✅ WebSocket connected. Total connections: {len(manager.active_connections)}")
    
    try:
        # Send initial connection message immediately
        await websocket.send_json({
            "type": "connected",
            "message": "WebSocket connected successfully"
        })
        print("✅ Sent initial connection message")
        
        # Simple message loop - just wait for messages
        while True:
            try:
                # Wait for any message
                message = await websocket.receive()
                
                # Handle different message types
                if message.get("type") == "websocket.disconnect":
                    print("✅ WebSocket client disconnected")
                    break
                    
                elif message.get("type") == "websocket.receive":
                    if "text" in message:
                        data = message["text"]
                        try:
                            # Parse and handle ping
                            parsed = json.loads(data)
                            if parsed.get("type") == "ping":
                                await websocket.send_json({"type": "pong"})
                            else:
                                await websocket.send_json({"type": "echo", "data": data})
                        except json.JSONDecodeError:
                            await websocket.send_json({"type": "echo", "data": data})
                        except Exception as e:
                            print(f"Error processing message: {e}")
                            
            except WebSocketDisconnect:
                print("✅ WebSocket disconnected normally")
                break
            except Exception as e:
                error_str = str(e)
                # Check if it's a disconnect error
                if "disconnect" in error_str.lower() or "closed" in error_str.lower() or "1006" in error_str:
                    print("✅ WebSocket closed")
                    break
                print(f"⚠️ WebSocket error: {e}")
                # Small delay before continuing
                await asyncio.sleep(0.1)
                continue
                
    except WebSocketDisconnect:
        print("✅ WebSocket disconnected")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            manager.disconnect(websocket)
            print(f"✅ WebSocket cleaned up. Remaining connections: {len(manager.active_connections)}")
        except Exception as e:
            print(f"⚠️ Error disconnecting WebSocket: {e}")

@app.post("/api/tasks/execute")
async def execute_task(request: TaskRequest):
    try:
        print(f"Task received: {request.task}")
        agent = BrowserAgent(use_existing_browser=True)
        
        # Broadcast task start
        await manager.broadcast({
            "type": "task_started",
            "task": request.task,
            "status": "running"
        })
        
        # Create callback function for real-time updates
        async def callback(msg):
            try:
                await manager.broadcast(msg)
            except Exception as e:
                print(f"Callback error: {e}")
        
        # Execute task
        print("Executing task...")
        result = await agent.execute_task(
            task=request.task,
            url=request.url,
            use_ai=request.use_ai,
            callback=callback
        )
        
        print(f"Task completed: {result}")
        
        # Check if task was successful
        if result.get("success", False):
            # Broadcast task completion
            await manager.broadcast({
                "type": "task_completed",
                "task": request.task,
                "result": result,
                "status": "completed"
            })
            
            return JSONResponse({
                "success": True,
                "result": result,
                "message": "Task executed successfully"
            })
        else:
            # Task failed but we have error info
            await manager.broadcast({
                "type": "task_error",
                "task": request.task,
                "error": result.get("error", "Unknown error"),
                "status": "error"
            })
            
            return JSONResponse(
                status_code=200,  # Return 200 with error info instead of 500
                content={
                    "success": False,
                    "result": result,
                    "message": "Task execution failed",
                    "error": result.get("error", "Unknown error")
                }
            )
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Task execution error: {e}")
        print(f"Traceback: {error_trace}")
        
        await manager.broadcast({
            "type": "task_error",
            "task": request.task,
            "error": str(e),
            "status": "error"
        })
        
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": str(e),
                "message": "Task execution failed"
            }
        )

@app.get("/api/tasks/history")
async def get_task_history():
    # In a real app, this would fetch from a database
    return {"tasks": []}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

