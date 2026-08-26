import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // 케어 서버는 노드 런타임에서만 돈다. SQLite 는 Node 22+ 표준 라이브러리라
  // 번들러가 건드리지 않도록 밖으로 빼 둔다.
  serverExternalPackages: ["web-push"],   // node: 로 시작하는 표준 모듈은 번들러가 알아서 밖에 둔다
  async headers() {
    return [
      { source: "/sw.js", headers: [{ key: "Cache-Control", value: "no-cache, no-store, must-revalidate" }, { key: "Service-Worker-Allowed", value: "/" }] },
      { source: "/manifest.webmanifest", headers: [{ key: "Cache-Control", value: "public, max-age=3600" }] },
    ];
  },
};

export default nextConfig;
