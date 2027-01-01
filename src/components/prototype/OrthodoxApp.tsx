"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, BellOff } from "lucide-react";
import type { BaptismProfile, Interest, Level, ReaderTarget, Screen } from "@/lib/app-data";
import { STORAGE_KEYS } from "@/lib/app-data";
import type { ChurchSpot } from "@/lib/content/patriarchia";
import { trackEvent, trackTab } from "@/lib/analytics";
import { computeStreak, lsGet, lsGetStrArray, lsSet, todayKey } from "@/lib/storage";
import {
  denyNotifications,
  getGeoPoint,
  getMiniAppUser,
  initBridge,
  isInsideSocialApp,
  MOSCOW_CENTER,
  requestNotifications,
  type GeoPoint,
  type MiniAppUser,
} from "@/lib/bridge";
import { SeraphBadge } from "./bits";
import ReaderOverlay from "./ReaderOverlay";
import TempleSheet from "./TempleSheet";
import OnboardingScreen from "./screens/OnboardingScreen";
import HomeScreen from "./screens/HomeScreen";
import CalendarScreen from "./screens/CalendarScreen";
import PrayerScreen from "./screens/PrayerScreen";
import MapScreen from "./screens/MapScreen";
import WordScreen from "./screens/WordScreen";
import QuestionScreen from "./screens/QuestionScreen";
import MoreScreen from "./screens/MoreScreen";
import CommunityScreen from "./screens/CommunityScreen";
import BottomNav, { type TabId } from "./BottomNav";

/* ── Маркер успешной загрузки JS (см. layout.tsx) ──
   Экран «Приложение не загрузилось» показывается, только если этот
   модуль так и не выполнился за 5 с (битые чанки / старый webview). */
if (typeof window !== "undefined") {
  (window as unknown as { __PR_BOOTED?: boolean }).__PR_BOOTED = true;
  try {
    const boot = document.getElementById("pr-boot");
    if (boot) boot.style.display = "none";
  } catch {
    /* не критично */
  }
}

/* ── Флаги сервисов ──
   «Вопрос священнику» скрыт (решение проекта): база готовых ответов
   переехала в библиотеку → «Ответы».  Код сохранён — вернуть: true.
   «Подарки» убраны (решение проекта 18.12.2026): кнопки скрыты с Дома,
   из «Ещё» и Сообщества, модалка GiftModal и константы каталога удалены.
   «Сообщество» убрано (решение проекта): поделиться можно кнопкой
   «Рассказать друзьям» и быстрым действием на Дому. Код экрана сохранён. */
const FEATURES = { askPriest: false, community: false } as const;

export default function OrthodoxApp() {
  /* ── Онбординг и профиль ── */
  const [ready, setReady] = useState(false);
  const [screen, setScreen] = useState<Screen>("onboarding");
  const [level, setLevel] = useState<Level | null>(null);
  const [interests, setInterests] = useState<Interest[]>([]);
  const [profile, setProfile] = useState<BaptismProfile | null>(null);
  const [notif, setNotif] = useState(true);
  const [onboardedOnce, setOnboardedOnce] = useState(false);

  /* ── Пользователь и гео (VK Bridge) ── */
  const [user, setUser] = useState<MiniAppUser>({ firstName: "гость", isDemo: true });
  const [geo, setGeo] = useState<GeoPoint>(MOSCOW_CENTER);
  const [geoAsked, setGeoAsked] = useState(false);

  /* ── Практика ── */
  const [prayerLog, setPrayerLog] = useState<string[]>([]);
  const streak = computeStreak(prayerLog);

  const [likedVerses, setLikedVerses] = useState<string[]>([]);
  const [textScale, setTextScale] = useState(100); // % масштаба интерфейса
  const [dark, setDark] = useState(false);

  /* ── Оверлеи ── */
  const [readerTarget, setReaderTarget] = useState<ReaderTarget | null>(null);
  const [libTick, setLibTick] = useState(0); // перечитать закладки после закрытия читалки
  const [selectedSpot, setSelectedSpot] = useState<ChurchSpot | null>(null);
  const [visitedTemples, setVisitedTemples] = useState<string[]>([]);

  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const toast = useCallback((m: string) => {
    setToastMsg(m);
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToastMsg(null), 2600);
  }, []);

  /* ── Восстановление состояния и инициализация моста ── */
  useEffect(() => {
    const onboarded = lsGet<boolean>(STORAGE_KEYS.onboarded, false);
    const lv = lsGet<Level | null>(STORAGE_KEYS.level, null);
    /* Интересы: новый формат — массив; миграция со старого одиночного значения.
       Если в хранилище не массив (данные старой версии) — читаем одиночное значение. */
    let ints = lsGet<Interest[] | null>(STORAGE_KEYS.interests, null);
    if (!Array.isArray(ints)) {
      const single = lsGet<Interest | null>(STORAGE_KEYS.interest, null);
      ints = single ? [single] : [];
    }
    const prof = lsGet<BaptismProfile | null>(STORAGE_KEYS.profile, null);
    /* Молитвы/избранные стихи: данные старых версий могли лежать строкой или картой —
       lsGetStrArray приводит любой формат к массиву строк (иначе белый экран). */
    const log = lsGetStrArray(STORAGE_KEYS.prayerLog);
    const likes = lsGetStrArray(STORAGE_KEYS.likedVerses);
    /* Размер текста: новый ключ pr.textScale; миграция со старого pr.fontBig */
    const savedScale = lsGet<number | null>(STORAGE_KEYS.textScale, null);
    const oldFontBig = lsGet<boolean>(STORAGE_KEYS.fontBig, false);
    const scale = savedScale ?? (oldFontBig ? 115 : 100);
    setTextScale(scale);
    document.documentElement.style.fontSize = `${Math.round(16 * scale) / 100}px`;
    /* Тема: миграция со старого ключа «Вечернее чтение» */
    const theme = lsGet<"light" | "dark" | null>(STORAGE_KEYS.theme, null);
    const oldEvening = lsGet<boolean>(STORAGE_KEYS.evening, false);
    const isDark = theme ? theme === "dark" : oldEvening;
    /* Ранее посещения хранились числами статических храмов — мигрируем в ключи */
    const visitedRaw = lsGet<unknown[]>(STORAGE_KEYS.visitedTemples, []);
    const visited = (Array.isArray(visitedRaw) ? visitedRaw : []).map((x) =>
      typeof x === "number" ? "s" + x : String(x)
    );

    setLevel(lv);
    setInterests(ints);
    setProfile(prof);
    setPrayerLog(log);
    setLikedVerses(likes);
    setDark(isDark);
    setVisitedTemples(visited);
    /* Уведомления: выбор из онбординга/настроек сохраняется (раньше терялся) */
    setNotif(lsGet<boolean>(STORAGE_KEYS.notif, true));
    setOnboardedOnce(Boolean(onboarded));
    setScreen(onboarded ? "home" : "onboarding");

    (async () => {
      await initBridge();
      const u = await getMiniAppUser();
      /* Вне соцсети (демо) показываем сохранённое имя — чтобы баннер именин работал */
      if (u.isDemo) {
        const saved = lsGet<string>(STORAGE_KEYS.userName, "");
        if (saved) setUser({ firstName: saved, isDemo: true });
        else setUser(u);
      } else {
        setUser(u);
        lsSet(STORAGE_KEYS.userName, u.firstName);
      }
      setReady(true);
      /* Гео — только если пользователь разрешил ранее (кнопкой в онбординге/Ещё) */
      const geoAllowed = lsGet<boolean>(STORAGE_KEYS.geo, true);
      if (geoAllowed) {
        const p = await getGeoPoint();
        if (p) {
          setGeo(p);
          setGeoAsked(true);
        }
      }
    })();
  }, []);

  const finishOnboarding = (
    lv: Level,
    ints: Interest[],
    g: boolean,
    n: boolean,
    prof: BaptismProfile
  ) => {
    setLevel(lv);
    setInterests(ints);
    setProfile(prof);
    setNotif(n);
    lsSet(STORAGE_KEYS.onboarded, true);
    lsSet(STORAGE_KEYS.level, lv);
    lsSet(STORAGE_KEYS.interests, ints);
    lsSet(STORAGE_KEYS.profile, prof);
    lsSet(STORAGE_KEYS.geo, g);
    lsSet(STORAGE_KEYS.notif, n);
    /* уже онбордингнуты в этой сессии — повторная анкета получит кнопку выхода */
    setOnboardedOnce(true);
    setScreen("home");
    toast(lv === "beginner" ? "Мир вам! Начнём с малого — всё подскажем" : "Мир вам! Рады видеть снова");
    if (g) {
      getGeoPoint().then((p) => {
        if (p) {
          setGeo(p);
          setGeoAsked(true);
        }
      });
    }
    if (n) {
      requestNotifications().then((ok) => {
        if (!ok) toast("Уведомления включатся после публикации приложения в ОК");
      });
    }
  };

  /* ── Пропуск знакомства: онбординг опционален (1.6.7) ──
     Входим в приложение сразу, с безопасными дефолтами.
     Гео и уведомления при пропуске НЕ выпрашиваем: пользователь
     согласия не давал — гео сохраняем false, чтобы при следующем
     запуске не поднялся запрос разрешения сам (включается в «Ещё»). */
  const skipOnboarding = () => {
    const defLevel: Level = "beginner";
    const defProfile: BaptismProfile = { baptismName: null, baptismDate: null };
    setLevel(defLevel);
    setInterests([]);
    setProfile(defProfile);
    setNotif(true);
    lsSet(STORAGE_KEYS.onboarded, true);
    lsSet(STORAGE_KEYS.level, defLevel);
    lsSet(STORAGE_KEYS.interests, []);
    lsSet(STORAGE_KEYS.profile, defProfile);
    lsSet(STORAGE_KEYS.geo, false);
    lsSet(STORAGE_KEYS.notif, true);
    setOnboardedOnce(true);
    setScreen("home");
    toast("Знакомство пропустили — настроить можно в «Ещё» в любой момент");
  };

  /* ── Отметки молитвенного правила ── */
  const completeRule = (kind: "morning" | "evening") => {
    setPrayerLog((log) => {
      const t = todayKey();
      const stamp = `${t}:${kind}`;
      if (log.some((x) => x.startsWith(t))) return log;
      const next = [...log, t];
      lsSet(STORAGE_KEYS.prayerLog, next);
      return next;
    });
    toast(
      kind === "morning"
        ? "Утреннее правило отмечено. Мир вашему дому!"
        : "Вечернее правило отмечено. Храни вас Господь!"
    );
  };

  const toggleLikeVerse = (ref: string) => {
    setLikedVerses((v) => {
      const next = v.includes(ref) ? v.filter((x) => x !== ref) : [...v, ref];
      lsSet(STORAGE_KEYS.likedVerses, next);
      if (!v.includes(ref)) {
        toast("Сохранено в ваших избранных стихах");
      }
      return next;
    });
  };

  const toggleVisitTemple = (key: string) => {
    setVisitedTemples((v) => {
      const next = v.includes(key) ? v : [...v, key];
      lsSet(STORAGE_KEYS.visitedTemples, next);
      return next;
    });
  };

  const setDarkPersist = (v: boolean) => {
    setDark(v);
    lsSet(STORAGE_KEYS.theme, v ? "dark" : "light");
  };

  /* ── Уведомления: единый переключатель для колокольчика и «Ещё» ──
     Стейт меняется мгновенно (оптимистично), платформенный вызов идёт в фоне:
     в webview ОК bridge может отвечать с задержкой — раньше колокольчик
     «замирал» на пару секунд и казалось, что стейт не меняется. */
  const toggleNotif = useCallback(async (v: boolean): Promise<boolean> => {
    setNotif(v);
    lsSet(STORAGE_KEYS.notif, v);
    const ok = v ? await requestNotifications() : await denyNotifications();
    trackEvent(v ? "notif_on" : "notif_off", { ok: ok ? "1" : "0" });
    return ok;
  }, []);

  const setTextScalePersist = (v: number) => {
    setTextScale(v);
    lsSet(STORAGE_KEYS.textScale, v);
    document.documentElement.style.fontSize = `${Math.round(16 * v) / 100}px`;
  };

  const reRunSurvey = () => {
    setScreen("onboarding");
  };

  const go = useCallback((s: Screen) => {
    trackTab(s);
    setScreen(s);
    if (s !== "onboarding") window.scrollTo({ top: 0 });
  }, []);

  /* ── Гео обновляется с экрана карты («Где я») через событие ── */
  useEffect(() => {
    const handler = (e: Event) => {
      const detail = (e as CustomEvent<{ lat: number; lng: number }>).detail;
      if (detail && typeof detail.lat === "number" && typeof detail.lng === "number") {
        setGeo({ lat: detail.lat, lng: detail.lng, accurate: true });
      }
    };
    window.addEventListener("pr-geo", handler);
    return () => window.removeEventListener("pr-geo", handler);
  }, []);

  const openReader = useCallback((t: ReaderTarget) => {
    setReaderTarget(t);
  }, []);

  const closeReader = useCallback(() => {
    setReaderTarget(null);
    setLibTick((t) => t + 1);
  }, []);

  const tabFor = (s: Screen): TabId => {
    if (s === "home") return "home";
    if (s === "calendar") return "calendar";
    if (s === "prayer") return "prayer";
    if (s === "word") return "library";
    if (s === "map") return "map";
    return "more";
  };

  const subScreenTitle =
    screen === "word"
      ? "Библиотека"
      : screen === "question"
        ? "Вопрос священнику"
        : null;

  const firstName = user.firstName || "гость";
  const inside = isInsideSocialApp();

  return (
    <div
      className={`pr-root min-h-dvh w-full flex justify-center ${dark ? "pr-dark" : ""}`}
      style={{ background: "var(--an-bg)" }}
    >
      <div className="app-column relative w-full max-w-[480px] flex flex-col">
        {/* Аппбар */}
        <header
          className="sticky top-0 z-30 flex items-center gap-2.5 px-3.5 py-2.5 border-b backdrop-blur-sm"
          style={{
            background: "var(--an-bar)",
            borderColor: "var(--an-line)",
            /* Safe-area сверху: в полноэкранном webview ОК (iOS, viewport-fit=cover)
               контент рисуется под статус-баром — без отступа часы/батарейка
               накладываются на заголовок приложения (скрин IMG_1576).
               На десктопе и в не-fullscreen режиме env() = 0 — просто py-2.5. */
            paddingTop: "calc(env(safe-area-inset-top, 0px) + 0.625rem)",
          }}
        >
          {subScreenTitle ? (
            <button
              aria-label="Назад"
              onClick={() => go("home")}
              className="w-9 h-9 rounded-lg flex items-center justify-center hover:bg-black/5 transition-colors"
              style={{ color: "var(--an-ink)" }}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M15 18 L9 12 L15 6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
          ) : null}
          {/* Лого + заголовок — единая кнопка «На главную»: раньше шапку сложно
              было понять (подпись экрана «Ещё» выглядела как нерабочая ссылка) */}
          <button
            onClick={() => go("home")}
            aria-label="На главную — Дом"
            title="На главную"
            className="flex items-center gap-2.5 flex-1 min-w-0 text-left cursor-pointer hover:opacity-80 transition-opacity"
          >
            {!subScreenTitle && <SeraphBadge size={32} />}
            <div className="flex-1 min-w-0">
              <div className="pr-display text-[1.08rem] leading-tight truncate" style={{ color: "var(--an-ink)" }}>
                {subScreenTitle ?? "Православные"}
              </div>
              <div className="text-[0.6rem] leading-tight truncate" style={{ color: "var(--an-ink-soft)" }}>
                {screen === "home" && (firstName ? `Мир вам, ${firstName}` : "Мир вам!")}
                {screen === "calendar" && "Календарь и святцы"}
                {screen === "prayer" && "Молитвослов"}
                {screen === "map" && "Храмы рядом"}
                {screen === "more" && "Настройки и разделы"}
                {screen === "word" && "Библия, жития, отцы — с закладками"}
                {screen === "question" && "Писание и вопросы"}
              </div>
            </div>
          </button>
          {/* Колокольчик — только на вебе (вне соцсети). Внутри ОК правый
              верхний угол шапки занят нативной капсулой «⋯ | ✕» (примерно
              100×36pt ниже статус-бара): она перехватывает касания, и кнопка
              под ней была бы мертва. Внутри соцсети уведомления включаются
              в «Ещё» → «Уведомления ОК» и на шаге 3 онбординга. */}
          {!inside && (
            <button
              aria-label={notif ? "Уведомления включены — выключить" : "Уведомления выключены — включить"}
              aria-pressed={notif}
              title={notif ? "Уведомления включены — выключить" : "Уведомления выключены — включить"}
              onClick={() => {
                const v = !notif;
                /* Тост — мгновенно; платформенный вызов — в фоне */
                toast(v ? "Уведомления включены: правило, праздники, именины" : "Уведомления выключены");
                void toggleNotif(v).then((ok) => {
                  if (!ok) {
                    toast(
                      v
                        ? "Уведомления включатся после публикации приложения в ОК"
                        : "Кнопка ОК недоступна — выключите в настройках ОК"
                    );
                  }
                });
              }}
              className="relative w-9 h-9 rounded-lg flex items-center justify-center hover:bg-black/5 transition-colors cursor-pointer"
              style={{ color: notif ? "var(--an-ink)" : "var(--an-ink-faint)" }}
            >
              {notif ? <Bell size={17} /> : <BellOff size={17} />}
              {notif && (
                <span
                  aria-hidden="true"
                  className="absolute top-1 right-1.5 w-2 h-2 rounded-full animate-pulse-dot"
                  style={{ background: "var(--an-accent)" }}
                />
              )}
            </button>
          )}
        </header>

        {/* Контент экрана */}
        <main className="flex-1 w-full text-[0.9rem]" style={{ color: "var(--an-ink)" }}>
          {screen === "onboarding" && (
            <OnboardingScreen
              onFinish={finishOnboarding}
              onSkip={skipOnboarding}
              toast={toast}
              canExit={onboardedOnce}
              onExit={() => go("home")}
            />
          )}
          {screen === "home" && (
            <HomeScreen
              level={level}
              interests={interests}
              userName={firstName}
              baptismName={profile?.baptismName ?? null}
              geo={geo}
              go={go}
              likedVerses={likedVerses}
              toggleLikeVerse={toggleLikeVerse}
              morningDone={prayerLog.some((x) => x.startsWith(todayKey()))}
              streak={streak}
              toast={toast}
              ready={ready}
              inside={inside}
            />
          )}
          {screen === "calendar" && <CalendarScreen go={go} toast={toast} />}
          {screen === "prayer" && (
            <PrayerScreen
              level={level}
              streak={streak}
              onComplete={completeRule}
              toast={toast}
            />
          )}
          {screen === "map" && (
            <MapScreen
              geo={geo}
              geoAsked={geoAsked}
              toast={toast}
              onSelectSpot={setSelectedSpot}
              setGeoAsked={setGeoAsked}
            />
          )}
          {screen === "word" && (
            <WordScreen
              likedVerses={likedVerses}
              toggleLikeVerse={toggleLikeVerse}
              share={async (text) => {
                const { shareApp } = await import("@/lib/bridge");
                const how = await shareApp(text);
                toast(
                  how === "clipboard"
                    ? "Стих скопирован — вставьте в пост или сообщение ОК"
                    : "Открываем окно публикации ОК"
                );
              }}
              openReader={openReader}
              libTick={libTick}
              toast={toast}
            />
          )}
          {FEATURES.askPriest && screen === "question" && <QuestionScreen toast={toast} />}
          {FEATURES.community && screen === "community" && (
            <CommunityScreen
              share={async (text) => {
                const { shareApp, inviteFriends } = await import("@/lib/bridge");
                void inviteFriends;
                const how = await shareApp(text);
                toast(
                  how === "clipboard"
                    ? "Текст скопирован — вставьте в ленту ОК"
                    : "Открываем окно публикации ОК"
                );
              }}
              toast={toast}
            />
          )}
          {screen === "more" && (
            <MoreScreen
              level={level}
              userName={firstName}
              profile={profile}
              go={go}
              reRunSurvey={reRunSurvey}
              dark={dark}
              setDark={setDarkPersist}
              textScale={textScale}
              setTextScale={setTextScalePersist}
              notif={notif}
              toggleNotif={toggleNotif}
              toast={toast}
              inside={inside}
            />
          )}
        </main>

        {/* Нижняя навигация */}
        {screen !== "onboarding" && (
          <div
            className="sticky bottom-0 z-30"
            style={{ paddingBottom: "env(safe-area-inset-bottom, 0px)" }}
          >
            <BottomNav active={tabFor(screen)} onChange={go} />
          </div>
        )}

        {/* Тост */}
        {toastMsg && (
          <div
            className="animate-toast fixed left-1/2 z-50 max-w-[86%] px-4 py-2.5 rounded-xl text-center text-[0.78rem] shadow-xl"
            style={{
              /* Токены темы: в тёмной теме тост светлый с тёмным текстом —
                 раньше он был тёмным на тёмном и сливался с фоном */
              background: "var(--an-ink)",
              color: "var(--an-bg)",
              border: "1px solid rgba(255,255,255,.14)",
              /* Не под «домик» iPhone и не вплотную к нижней навигации */
              bottom: "calc(env(safe-area-inset-bottom, 0px) + 5rem)",
            }}
            role="status"
          >
            {toastMsg}
          </div>
        )}

        {/* Оверлеи */}
        {readerTarget && <ReaderOverlay target={readerTarget} onClose={closeReader} toast={toast} />}
        {selectedSpot !== null && (
          <TempleSheet
            spot={selectedSpot}
            visited={visitedTemples.includes(selectedSpot.key)}
            geo={geo}
            onClose={() => setSelectedSpot(null)}
            onVisit={() => {
              toggleVisitTemple(selectedSpot.key);
              toast("Отметка сохранена — поделитесь в ленту!");
            }}
            toast={toast}
          />
        )}
      </div>
    </div>
  );
}
