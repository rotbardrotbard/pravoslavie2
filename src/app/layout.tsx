import type { Metadata, Viewport } from "next";
import { Analytics } from "@vercel/analytics/react";
import "./globals.css";
import "./fonts.css"; // самохостинг шрифтов — внешние запросы к Google убраны
import { Toaster } from "@/components/ui/toaster";

export const metadata: Metadata = {
  title: "Православные — мини-приложение для ОК",
  description:
    "Православный ежедневник внутри Одноклассников: святцы и посты, молитвослов, стих дня и Евангелие, православная библиотека — жития, святые отцы, ответы на вопросы, храмы рядом на карте. Платформа VK Mini Apps (vk_client=ok).",
  manifest: "/manifest.webmanifest",
  icons: {
    /* Иконка — шестикрылый серафим (1.6.8): favicon, «На экран домой»
       (apple-touch 180) и PWA-иконки 192/512 — один знак во всех местах */
    icon: [
      { url: "/icons/seraph-192.png", sizes: "192x192", type: "image/png" },
      { url: "/favicon.ico", sizes: "any" },
      { url: "/favicon-32.png", sizes: "32x32", type: "image/png" },
    ],
    apple: [{ url: "/icons/seraph-180.png", sizes: "180x180", type: "image/png" }],
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  userScalable: false,
  /* viewport-fit=cover: в полноэкранном webview ОК (iOS) страница рисуется
     и под статус-баром — без него env(safe-area-inset-*) всегда 0, и шапка
     уезжает под часы/«батарейку» (скрин пользователя IMG_1576).
     interactiveWidget=resizes-content: в webview ОК на Android клавиатура
     СЖИМАЕТ вьюпорт, а не рисуется поверх (поведение Chrome 108+ по умолчанию
     «resizes-visual» прятало кнопки под клавиатуру — скрин IMG_1577). */
  viewportFit: "cover",
  interactiveWidget: "resizes-content",
  themeColor: "#f5f5f5",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ru" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `try{var s=localStorage.getItem("pr.textScale");var v=s!=null?JSON.parse(s):null;if(v==null){var f=localStorage.getItem("pr.fontBig");v=f!=null&&JSON.parse(f)?115:100}if(v&&v!==100){document.documentElement.style.fontSize=(Math.round(16*v)/100)+"px"}}catch(e){}`,
          }}
        />
      </head>
      <body className="antialiased bg-background text-foreground">
        {children}
        <Toaster />

        {/* Vercel Web Analytics: без cookie, работает в webview ОК.
            События продукта — через обёртку @/lib/analytics. */}
        <Analytics />

        {/* Экран «не загрузилось» — появляется ТОЛЬКО если JS-чанки не стартовали
            за 5 с (битые чанки, старый webview, зависшая сеть). В норме React
            ставит window.__PR_BOOTED и экран так и не показывается. Кнопка —
            обычная ссылка: работает даже если JS недоступен вовсе. */}
        <div
          id="pr-boot"
          style={{
            display: "none",
            position: "fixed",
            inset: 0,
            zIndex: 9999,
            background: "#f5f5f5",
            alignItems: "center",
            justifyContent: "center",
            padding: 24,
          }}
        >
          <div
            style={{
              maxWidth: 300,
              textAlign: "center",
              fontFamily: "Golos Text, system-ui, sans-serif",
            }}
          >
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                marginBottom: 16,
              }}
            >
              {/* Иконка-серафим — тот же знак, что в шапке и favicon (1.6.8) */}
              <img
                src="/icons/seraph-192.png"
                alt=""
                width={48}
                height={48}
                style={{ borderRadius: 9, display: "block" }}
              />
            </span>
            <div style={{ fontSize: 16, fontWeight: 600, color: "#181d24", marginBottom: 6 }}>
              Приложение не загрузилось
            </div>
            <p style={{ fontSize: 13, lineHeight: 1.5, color: "#777f86", margin: "0 0 18px" }}>
              Проверьте подключение к интернету и обновите страницу. Если не помогает —
              закройте приложение и откройте заново.
            </p>
            <a
              href=""
              style={{
                display: "inline-block",
                padding: "11px 22px",
                borderRadius: 12,
                background: "#a8821f",
                color: "#ffffff",
                fontSize: 14,
                fontWeight: 600,
                textDecoration: "none",
              }}
            >
              Обновить
            </a>
          </div>
        </div>
        <script
          dangerouslySetInnerHTML={{
            __html: `setTimeout(function(){try{if(!window.__PR_BOOTED){var el=document.getElementById("pr-boot");if(el)el.style.display="flex"}}catch(e){}},5000)`,
          }}
        />
      </body>
    </html>
  );
}
