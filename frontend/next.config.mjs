/** @type {import('next').NextConfig} */
// O navegador só fala com o endereço do site (mesma origem). O Next repassa /api e /media para a API.
// Em produção (Azure) defina API_URL com o endereço da API.
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

const nextConfig = {
  output: "standalone",
  poweredByHeader: false,
  // esconde o botão redondo "N" que o Next.js mostra no canto da tela quando o site roda em modo de desenvolvimento
  devIndicators: false,
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${API_URL}/api/:path*` },
      { source: "/media/:path*", destination: `${API_URL}/media/:path*` },
    ];
  },
};

export default nextConfig;
