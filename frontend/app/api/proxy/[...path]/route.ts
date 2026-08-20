import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const BACKEND_API_KEY = process.env.BACKEND_API_KEY || "dev-api-key";

async function proxyRequest(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = params.path.join("/");
  const url = new URL(request.url);
  
  // Construct the target URL
  const targetUrl = `${BACKEND_URL}/api/v1/${path}${url.search}`;
  
  // Prepare headers, excluding host-specific headers
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("referer");
  headers.delete("origin");
  
  // Inject the secure backend API key
  headers.set("X-API-Key", BACKEND_API_KEY);

  try {
    const fetchOptions: RequestInit = {
      method: request.method,
      headers,
      // Only include body if it's not a GET/HEAD request
      body: ["GET", "HEAD"].includes(request.method) ? undefined : await request.blob(),
      // In Next.js App Router, using Node's standard fetch handles duplex appropriately for standard bodies
    };

    const response = await fetch(targetUrl, fetchOptions);

    // Create the response to send back to the client
    const responseHeaders = new Headers(response.headers);
    responseHeaders.delete("content-encoding");

    return new NextResponse(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: responseHeaders,
    });
  } catch (error: any) {
    console.error("Proxy error:", error);
    return NextResponse.json(
      { error: { code: "proxy_error", message: "Failed to connect to backend service" } },
      { status: 502 }
    );
  }
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const DELETE = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
