import type { NextConfig } from "next";
import path from "node:path";

if (process.env.NODE_ENV === "production" && process.env.NEXT_PUBLIC_DEMO_MODE === "true") {
  throw new Error("NEXT_PUBLIC_DEMO_MODE must be false in production builds.");
}
if (process.env.NODE_ENV === "production" && !process.env.FASTAPI_INTERNAL_URL) {
  throw new Error("FASTAPI_INTERNAL_URL is required for production builds.");
}

const nextConfig: NextConfig = {
  distDir: process.env.NEXT_DIST_DIR || ".next",
  output: "standalone",
  poweredByHeader: false,
  typedRoutes: true,
  outputFileTracingRoot: path.join(__dirname),
  allowedDevOrigins: ["http://127.0.0.1:3000", "http://localhost:3000"],
};

export default nextConfig;
