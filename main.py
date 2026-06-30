from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse

app = FastAPI()

# --- Connection Manager ---
class ConnectionManager:
    def __init__(self):
        # simpan websocket beserta nama pengirimnya
        self.active_connections: dict[WebSocket, str] = {}

    async def connect(self, websocket: WebSocket, username: str):
        await websocket.accept()
        self.active_connections[websocket] = username

    def disconnect(self, websocket: WebSocket):
        self.active_connections.pop(websocket, None)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()
# ---------------------------

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <input type="text" id="username" placeholder="Nama kamu" autocomplete="off"/>
        <button onclick="connect()">Masuk Room</button>
        <br><br>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off" disabled/>
            <button disabled id="sendBtn">Send</button>
        </form>
        <ul id='messages'></ul>
        <script>
            var ws;
            function connect() {
                var username = document.getElementById("username").value;
                if (!username) {
                    alert("Isi nama dulu!");
                    return;
                }
                ws = new WebSocket("ws://localhost:8000/ws?username=" + encodeURIComponent(username));
                ws.onmessage = function(event) {
                    var messages = document.getElementById('messages')
                    var message = document.createElement('li')
                    var content = document.createTextNode(event.data)
                    message.appendChild(content)
                    messages.appendChild(message)
                };
                document.getElementById("messageText").disabled = false;
                document.getElementById("sendBtn").disabled = false;
            }
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, username: str = Query(...)):
    await manager.connect(websocket, username)
    # Beritahu semua orang ada yang masuk
    await manager.broadcast(f"🔵 {username} masuk ke room")

    try:
        while True:
            data = await websocket.receive_text()
            # Sertakan nama pengirim di setiap pesan
            await manager.broadcast(f"{username}: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"🔴 {username} keluar dari room")