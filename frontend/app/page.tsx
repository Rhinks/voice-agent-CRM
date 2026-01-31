"use client";

import { LiveKitRoom, VideoConference } from "@livekit/components-react";
import "@livekit/components-styles";
import { useState } from "react";

export default function Home() {
  const [room] = useState("customer-support-room");
  const [name, setName] = useState("");
  const [token, setToken] = useState("");
  const [connected, setConnected] = useState(false);

  async function connect() {
    if (!name) {
      alert("Please enter your name");
      return;
    }
    try {
      const resp = await fetch("/api/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ identity: name }),
      });
      const data = await resp.json();
      setToken(data.token);
      setConnected(true);
    } catch (e) {
      console.error(e);
      alert("Failed to connect");
    }
  }

  if (!connected) {
    return (
      <div className="flex h-screen items-center justify-center bg-zinc-950 text-white font-sans">
        <div className="w-full max-w-md p-8 bg-zinc-900 rounded-xl shadow-2xl border border-zinc-800">
          <h1 className="text-3xl font-bold mb-2 text-center text-blue-400">Voice CRM</h1>
          <p className="text-zinc-400 text-center mb-8">Enter your name to connect with support</p>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1 text-zinc-300">Your Name</label>
              <input
                className="w-full p-3 rounded-lg bg-zinc-800 text-white border border-zinc-700 focus:ring-2 focus:ring-blue-500 outline-none transition"
                placeholder="e.g. John Doe"
                value={name}
                onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && connect()}
              />
            </div>

            <button
              className="w-full p-3 bg-blue-600 hover:bg-blue-500 rounded-lg font-semibold transition-all shadow-lg shadow-blue-900/20"
              onClick={connect}
            >
              Start Call
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <LiveKitRoom
      video={false}
      audio={true}
      token={token}
      serverUrl={process.env.NEXT_PUBLIC_LIVEKIT_URL}
      data-lk-theme="default"
      style={{ height: "100vh" }}
    >
      <VideoConference />
    </LiveKitRoom>
  );
}
