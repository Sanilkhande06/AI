import { defineConfig } from "vite";

export default defineConfig({
  server: {
    // getUserMedia requires a secure context; host on 0.0.0.0 for LAN testing over HTTPS if needed.
    host: true,
  },
});
