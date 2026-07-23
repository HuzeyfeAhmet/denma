/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // packages/shared-types TypeScript kaynagi olarak import edildigi icin
  // Next tarafindan transpile edilmeli (monorepo workspace paketi).
  transpilePackages: ["@su-tup-bayii/shared-types"],
};

export default nextConfig;
