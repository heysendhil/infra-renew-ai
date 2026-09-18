import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Phase 24, Task 24.1: produces a minimal, self-contained
  // `.next/standalone` build (its own small `server.js` plus only the
  // node_modules the build actually traced as used) - Next.js's own
  // documented pattern for a lean production Docker image, instead of
  // copying the entire node_modules tree into the final image layer.
  output: "standalone",
};

export default nextConfig;
