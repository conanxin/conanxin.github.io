/** 页面样式的构建配置。改动 index.html 里的类名后，在本目录重新生成 tailwind.css：
 *  npx tailwindcss@3.4.17 -c tailwind.config.js -o tailwind.css --minify
 */
module.exports = {
  content: ['./index.html'],
  theme: {
    extend: {
      colors: {
        cream: '#F9F5EB',
        ink: '#1F2A3D',
        saddle: '#8B4513',
        forest: '#2E5A4C',
        divider: '#D4C9B0',
        muted: '#6B7280',
      },
      fontFamily: {
        serif: ['Georgia', 'Noto Serif SC', 'serif'],
        sans: ['system-ui', 'sans-serif'],
      },
    },
  },
};
