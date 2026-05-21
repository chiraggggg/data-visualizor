import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Allow plotly dynamic imports
  transpilePackages: ["react-plotly.js", "plotly.js"],
};

export default nextConfig;