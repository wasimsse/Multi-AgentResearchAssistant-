/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [
      { source: "/favicon.ico", destination: "/favicon.svg" },
      // Proxy API calls to the FastAPI backend (port 8001; 8000 often used by Docker)
      { source: "/api/:path*", destination: "http://localhost:8001/:path*" },
    ];
  },
};

module.exports = nextConfig;
