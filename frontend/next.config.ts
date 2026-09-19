import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Phase 24, Task 24.1: produces a minimal, self-contained
  // `.next/standalone` build (its own small `server.js` plus only the
  // node_modules the build actually traced as used) - Next.js's own
  // documented pattern for a lean production Docker image, instead of
  // copying the entire node_modules tree into the final image layer.
  output: "standalone",

  // Phase 26, Task 26.1: the same standard, low-risk response headers
  // backend/app/security/security_headers.py adds to every FastAPI
  // response - applied here to every page this app actually serves to
  // a real browser. No Content-Security-Policy is added, for the same
  // reason as the backend: tuning one correctly needs live, in-browser
  // verification this environment cannot perform (no browser
  // automation is authorized for V1) - a deliberate, disclosed scope
  // decision, not an oversight.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "Permissions-Policy", value: "geolocation=(), microphone=(), camera=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
