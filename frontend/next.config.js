const path = require('path');

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  webpack: (config, { isServer }) => {
    if (!isServer) {
      // Client-side: resolve @elevenlabs/client to browser build
      config.resolve.alias['@elevenlabs/client'] = path.resolve(
        __dirname,
        'node_modules/@elevenlabs/client/dist/platform/web/index.js'
      );
    } else {
      // Server-side: resolve to default build
      config.resolve.alias['@elevenlabs/client'] = path.resolve(
        __dirname,
        'node_modules/@elevenlabs/client/dist/index.js'
      );
    }
    return config;
  },
};

module.exports = nextConfig;
