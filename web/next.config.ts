import type { NextConfig } from "next";

// Static files for the browser-only edition (see preview/). Next.js does not
// support cacheComponents together with a static export.
const staticExport = process.env.ELEC_STATIC_EXPORT === "1";

const nextConfig: NextConfig = staticExport
  ? { output: "export" }
  : { cacheComponents: true, partialPrefetching: true };

export default nextConfig;
