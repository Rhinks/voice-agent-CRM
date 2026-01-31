import { AccessToken } from "livekit-server-sdk";
import { NextRequest, NextResponse } from "next/server";

export async function POST(req: NextRequest) {
    const body = await req.json();
    const identity = body.identity;

    if (!identity) {
        return NextResponse.json({ error: "Identity is required" }, { status: 400 });
    }

    // Generate a unique room name for each session
    const roomName = `support-${identity}-${Date.now()}`;
    const apiKey = process.env.LIVEKIT_API_KEY;
    const apiSecret = process.env.LIVEKIT_API_SECRET;

    if (!apiKey || !apiSecret) {
        return NextResponse.json({ error: "Server misconfigured" }, { status: 500 });
    }

    const at = new AccessToken(apiKey, apiSecret, { identity });

    // Grant permissions to join the room
    at.addGrant({
        roomJoin: true,
        room: roomName,
        canPublish: true,
        canSubscribe: true
    });

    return NextResponse.json({ token: await at.toJwt() });
}
