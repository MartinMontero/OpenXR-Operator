import { env } from "cloudflare:workers";

const SECURITY_HEADERS: Record<string, string> = {
	"Content-Security-Policy": [
		"default-src 'self'",
		"img-src 'self' data: blob:",
		"style-src 'self' 'unsafe-inline'",
		"script-src 'self' 'wasm-unsafe-eval'",
		// Same-origin GLB and browser-created blob texture URLs only.
		// Third-party asset, API, telemetry, and device connections stay blocked.
		"connect-src 'self' blob:",
		"form-action 'none'",
		"frame-ancestors 'none'",
		"base-uri 'none'",
		"object-src 'none'",
	].join("; "),
	"X-Frame-Options": "DENY",
	"X-Content-Type-Options": "nosniff",
	"Referrer-Policy": "strict-origin-when-cross-origin",
	"Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
	"Strict-Transport-Security": "max-age=31536000",
};

function withSecurityHeaders(response: Response): Response {
	const headers = new Headers(response.headers);
	for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
		headers.set(name, value);
	}
	return new Response(response.body, {
		status: response.status,
		statusText: response.statusText,
		headers,
	});
}

function json(request: Request, body: unknown, status = 200): Response {
	return withSecurityHeaders(
		new Response(request.method === "HEAD" ? null : JSON.stringify(body), {
			status,
			headers: {
				"Content-Type": "application/json; charset=utf-8",
				"Cache-Control": "no-store",
			},
		}),
	);
}

export default {
	async fetch(request): Promise<Response> {
		const url = new URL(request.url);
		if (request.method !== "GET" && request.method !== "HEAD") {
			const response = json(
				request,
				{ error: "method_not_allowed", message: "This public workspace is read-only." },
				405,
			);
			response.headers.set("Allow", "GET, HEAD");
			return response;
		}
		if (url.pathname === "/api/health") {
			return json(request, {
				status: "ok",
				service: "magic-lantern-public",
				hosting: "cloudflare-worker",
				publicWorkspace: true,
				godotControlPlane: "user-managed-runtime",
				taskSubmission: false,
				repository: env.REPOSITORY_URL,
			});
		}
		if (url.pathname.startsWith("/api/")) {
			return json(request, { error: "not_found" }, 404);
		}
		try {
			return withSecurityHeaders(await env.ASSETS.fetch(request));
		} catch (error) {
			console.error(
				JSON.stringify({
					message: "public asset request failed",
					path: url.pathname,
					error: error instanceof Error ? error.message : String(error),
				}),
			);
			return json(request, { error: "asset_unavailable" }, 500);
		}
	},
} satisfies ExportedHandler;
