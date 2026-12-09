/** @type {import('next').NextConfig} */
const nextConfig = {
  // Self-contained server bundle for the Docker image.
  output: "standalone",
  // `npm run dev` opened through VS Code port forwarding (dev tunnels) loads its scripts.
  allowedDevOrigins: ["*.devtunnels.ms"],
  cacheComponents: true,
  partialPrefetching: true,
  // The separate list pages were merged into Mashg'ulotlar (/practice). Detail pages
  // (/exams/[id]/..., /problems/[id], /tests/[id]/...) keep their URLs.
  redirects() {
    return [
      { source: "/exams", destination: "/practice#exams", permanent: false },
      { source: "/problems", destination: "/practice#problems", permanent: false },
      { source: "/tests", destination: "/practice#tests", permanent: false },
    ];
  },
};

export default nextConfig;
