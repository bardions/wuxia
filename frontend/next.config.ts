import type { NextConfig } from "next";

if (process.env.NODE_ENV === "production" && process.env.NEXT_PUBLIC_DEMO_MODE === "true") {
  throw new Error("NEXT_PUBLIC_DEMO_MODE must be false in production builds.");
}
if (process.env.NODE_ENV === "production" && !process.env.FASTAPI_INTERNAL_URL) {
  throw new Error("FASTAPI_INTERNAL_URL is required for production builds.");
}

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  experimental: {
    typedRoutes: true,
  },
};

export default nextConfig;
