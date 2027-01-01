/* ═══════════════════════════════════════════════════════════
   Аналитика мини-приложения — тонкая обёртка над Vercel Web
   Analytics (@vercel/analytics, включён с версии 1.6.6).

   Принципы:
   • аналитика НИКОГДА не должна ломать приложение — всё в try/catch;
   • никаких персональных данных: только имена событий и короткие
     неличные свойства (kind/tab/mode), без имён, дат крещения, гео;
   • в dev-режиме тихо (не шумим и не тратим лимиты);
   • события с маленькими строковыми значениями — под лимиты Vercel.
   ═══════════════════════════════════════════════════════════ */
import { track } from "@vercel/analytics";

type Props = Record<string, string>;

export function trackEvent(name: string, props?: Props): void {
  try {
    if (process.env.NODE_ENV !== "production") return;
    track(name, props);
  } catch {
    /* молча: аналитика не влияет на работу приложения */
  }
}

let lastTab = "";

/* Переходы по вкладкам/экранам. Дедуп подряд идущих одинаковых:
   тап «Дом», уже находясь на «Доме», не должен раздувать счётчик. */
export function trackTab(tab: string): void {
  if (tab === lastTab) return;
  lastTab = tab;
  trackEvent("tab_open", { tab });
}
