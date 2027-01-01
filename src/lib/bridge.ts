"use client";

/* ═══════════════════════════════════════════════════════════
   VK Bridge — интеграция с платформой VK Mini Apps / ОК.
   Все методы безопасны вне окружения соцсети: при отсутствии
   окружения возвращают fallback, приложение работает автономно.
   ═══════════════════════════════════════════════════════════ */

import bridge from "@vkontakte/vk-bridge";
import { lsGet, lsSet } from "./storage";
import { STORAGE_KEYS } from "./app-data";

export interface MiniAppUser {
  firstName: string;
  isDemo: boolean;
}

/* ── ОК JS SDK (FAPI) — имя именно из ОК ──
   Аватар не используется (решение проекта 18.12.2026: аватар из ОК
   мог подтягиваться из VK ID — убран вовсе; показываем только имя).
   Все шаги под таймаутами: любая неудача → фолбэк на VK Bridge. */
interface OkUserRaw {
  first_name?: string;
}

declare global {
  interface Window {
    FAPI?: {
      Util: { getRequestParameters: () => Record<string, string> };
      init: (server: string, link: string, key: string, onOk: () => void, onFail: (e?: unknown) => void) => void;
      client: {
        call: (m: Record<string, string>, cb: (st: boolean, data?: OkUserRaw, err?: unknown) => void) => void;
      };
    };
  }
}

/* Есть ли в URL параметры сессии ОК (iframe-приложение открыто в ОК) */
function hasOkParams(): boolean {
  if (typeof window === "undefined") return false;
  const p = new URLSearchParams(window.location.search);
  return Boolean(p.get("api_server") && (p.get("application_key") || p.get("session_key")));
}

let fapiPromise: Promise<boolean> | null = null;

/* Динамически подгружаем fapi5.js (только внутри ОК).
   Неудачная попытка НЕ кэшируется — следующая загрузка имеет право на успех. */
function loadOkFapi(): Promise<boolean> {
  if (typeof window === "undefined") return Promise.resolve(false);
  if (window.FAPI) return Promise.resolve(true);
  if (fapiPromise) return fapiPromise;
  fapiPromise = new Promise<boolean>((resolve) => {
    const s = document.createElement("script");
    s.src = "https://apiok.ru/js/fapi5.js";
    s.async = true;
    const done = (v: boolean) => {
      if (!v) fapiPromise = null; // медленная сеть — попробуем снова при следующем вызове
      resolve(v);
    };
    const timer = setTimeout(() => done(false), 6000);
    s.onload = () => {
      clearTimeout(timer);
      done(Boolean(window.FAPI));
    };
    s.onerror = () => {
      clearTimeout(timer);
      done(false);
    };
    document.head.appendChild(s);
  });
  return fapiPromise;
}

/* Имя из ОК: users.getCurrentUser (только имя, аватар не запрашиваем).
   Возвращает null, если SDK не инициализировался (не ОК / ошибка сети). */
async function getOkUser(): Promise<MiniAppUser | null> {
  if (!hasOkParams()) return null;
  if (!(await loadOkFapi())) return null;
  const F = window.FAPI;
  if (!F) return null;
  try {
    const params = F.Util.getRequestParameters();
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("fapi init timeout")), 4500);
      F.init(
        params.api_server,
        params.applink ?? params.api_server,
        params.application_key ?? "",
        () => {
          clearTimeout(timer);
          resolve();
        },
        () => {
          clearTimeout(timer);
          reject(new Error("fapi init fail"));
        }
      );
    });
    const u = await new Promise<OkUserRaw>((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("getCurrentUser timeout")), 4500);
      F.client.call(
        { method: "users.getCurrentUser", fields: "first_name" },
        (st, data) => {
          clearTimeout(timer);
          if (st && data) resolve(data);
          else reject(new Error("getCurrentUser fail"));
        }
      );
    });
    if (u && u.first_name) {
      const profile: MiniAppUser = {
        firstName: u.first_name,
        isDemo: false,
      };
      /* Кэш имени ОК: если SDK в следующий раз не ответит (медленная сеть,
         webview) — покажем сохранённое имя из ОК */
      lsSet(STORAGE_KEYS.okUser, { firstName: profile.firstName });
      return profile;
    }
  } catch {
    return null;
  }
  return null;
}

export interface GeoPoint {
  lat: number;
  lng: number;
  accurate: boolean;
}

let inited = false;

/* Обёртка с таймаутом: вне соцсети VK Bridge не отвечает на многие методы */
async function safeSend<T>(method: string, params?: Record<string, unknown>, ms = 2500): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("timeout")), ms);
    try {
      bridge
        .send<T>(method, params)
        .then((v) => {
          clearTimeout(timer);
          resolve(v);
        })
        .catch((e) => {
          clearTimeout(timer);
          reject(e);
        });
    } catch (e) {
      clearTimeout(timer);
      reject(e);
    }
  });
}

export async function initBridge(): Promise<void> {
  if (inited) return;
  try {
    await safeSend("VKWebAppInit", undefined, 1500);
    inited = true;
  } catch {
    /* вне соцсети — работаем в standalone-режиме */
  }
}

/* Имя: в ОК — штатный SDK ОК (users.getCurrentUser);
   если SDK не ответил, а в прошлом сеансе имя уже получали — кэш ОК;
   затем VK Bridge (VKWebAppGetUserInfo); вне соцсети — гость.
   Аватар не используется нигде (решение проекта 18.12.2026). */
export async function getMiniAppUser(): Promise<MiniAppUser> {
  const ok = await getOkUser();
  if (ok) return ok;
  if (hasOkParams()) {
    const cached = lsGet<{ firstName?: string } | null>(
      STORAGE_KEYS.okUser,
      null
    );
    if (cached && cached.firstName) {
      return { firstName: cached.firstName, isDemo: false };
    }
  }
  try {
    const u = await safeSend<{ first_name?: string }>(
      "VKWebAppGetUserInfo",
      undefined,
      2000
    );
    if (u && u.first_name) {
      return {
        firstName: u.first_name,
        isDemo: false,
      };
    }
  } catch {
    /* fallback ниже */
  }
  return { firstName: "гость", isDemo: true };
}

/* Геолокация: сначала VKWebAppGetGeodata, затем браузерная */
export async function getGeoPoint(): Promise<GeoPoint | null> {
  try {
    const g = await safeSend<{ available?: boolean; lat?: number; long?: number }>(
      "VKWebAppGetGeodata",
      undefined,
      2000
    );
    if (g && g.available && typeof g.lat === "number" && typeof g.long === "number") {
      return { lat: g.lat, lng: g.long, accurate: true };
    }
  } catch {
    /* fallback ниже */
  }
  if (typeof navigator !== "undefined" && navigator.geolocation) {
    try {
      const pos = await new Promise<GeolocationPosition>((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(resolve, reject, {
          timeout: 8000,
          maximumAge: 300_000,
        });
      });
      return { lat: pos.coords.latitude, lng: pos.coords.longitude, accurate: true };
    } catch {
      /* пользователь отказал или таймаут */
    }
  }
  return null;
}

/* Центр Москвы — стартовая точка карты */
export const MOSCOW_CENTER: GeoPoint = { lat: 55.7522, lng: 37.6156, accurate: false };

/* Поделиться (стих, открытка, ссылка на приложение) */
export async function shareApp(text: string, link?: string): Promise<"bridge" | "native" | "clipboard"> {
  try {
    await safeSend("VKWebAppShare", { link: link ?? APP_SHARE_URL }, 2500);
    return "bridge";
  } catch {
    /* попробуем нативный Web Share */
  }
  if (typeof navigator !== "undefined" && navigator.share) {
    try {
      await navigator.share({ title: "Православные", text, url: link ?? APP_SHARE_URL });
      return "native";
    } catch {
      /* пользователь отменил */
    }
  }
  try {
    await navigator.clipboard.writeText(`${text} ${link ?? APP_SHARE_URL}`);
    return "clipboard";
  } catch {
    return "clipboard";
  }
}

export const APP_SHARE_URL = "https://ok.ru/app/pravoslavnye";

/* Подарки убраны из приложения (решение проекта 18.12.2026):
   кнопки «Отправить подарок» скрыты с Дома, из «Ещё» и Сообщества,
   модалка GiftModal удалена — константы разделов каталога тоже. */

export function openExternal(url: string): boolean {
  if (typeof window === "undefined") return false;
  try {
    const w = window.open(url, "_blank");
    if (w) {
      /* рвём связь opener вручную — window.open с noopener вернул бы null */
      try {
        (w as Window).opener = null;
      } catch {
        /* не критично */
      }
      return true;
    }
    /* null — всплывающее окно заблокировано браузером */
    return false;
  } catch {
    return false;
  }
}

/* Пригласить друзей (VK-метод; в ОК отработает либо сам, либо fallback) */
export async function inviteFriends(): Promise<boolean> {
  try {
    await safeSend("VKWebAppShowInviteBox", undefined, 2500);
    return true;
  } catch {
    try {
      await safeSend("VKWebAppShare", { link: APP_SHARE_URL }, 2500);
      return true;
    } catch {
      return false;
    }
  }
}

/* Разрешение на уведомления */
export async function requestNotifications(): Promise<boolean> {
  try {
    await safeSend("VKWebAppAllowNotifications", undefined, 2500);
    return true;
  } catch {
    return false;
  }
}

/* Отключение уведомлений (на платформе может не поддерживаться — проверяем) */
export async function denyNotifications(): Promise<boolean> {
  try {
    await safeSend("VKWebAppDenyNotifications", undefined, 2500);
    return true;
  } catch {
    return false;
  }
}

/* Определяем, запущено ли приложение внутри соцсети */
export function isInsideSocialApp(): boolean {
  if (typeof window === "undefined") return false;
  const p = new URLSearchParams(window.location.search);
  return p.has("vk_app_id") || p.has("api_url") || p.get("vk_client") === "ok";
}
