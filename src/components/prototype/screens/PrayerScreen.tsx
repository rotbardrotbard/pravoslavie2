"use client";

import { useMemo, useState } from "react";
import { Bell, Bookmark, BookmarkCheck, ChevronDown, ChevronLeft, Flame, HeartHandshake } from "lucide-react";
import type { Level } from "@/lib/app-data";
import {
  eveningRule,
  morningRule,
  prayerNeeds,
  type Prayer,
} from "@/lib/content/prayers";
import { dayPlural, loadBookmarks, toggleBookmarkInStorage } from "@/lib/storage";
import { trackEvent } from "@/lib/analytics";
import { OrnamentDivider, PhotoBanner, SectionTitle } from "../bits";

export default function PrayerScreen({
  level,
  streak,
  onComplete,
  toast,
}: {
  level: Level | null;
  streak: number;
  onComplete: (k: "morning" | "evening") => void;
  toast: (m: string) => void;
}) {
  const [tab, setTab] = useState<"rule" | "needs">("rule");
  const [reading, setReading] = useState<{ rule: Prayer; kind: "morning" | "evening" } | null>(null);
  const [need, setNeed] = useState<Prayer | null>(null);
  const [idx, setIdx] = useState(0);
  const [showList, setShowList] = useState(false);
  /* ── Избранное: сохранение молитв (1.6.8) — в «Слове» → «Закладки» ── */
  /* Ключи сохранённых молитв пересчитываются после каждого тумблера (bmTick) */
  const [bmTick, setBmTick] = useState(0);
  const savedKeys = useMemo(() => new Set(loadBookmarks().map((b) => b.key)), [bmTick]);
  const isSaved = (key: string) => savedKeys.has(key);
  const togglePrayerBookmark = (key: string, title: string, body: string) => {
    const added = toggleBookmarkInStorage({
      key,
      kind: "prayer",
      title,
      snippet: body, // полный текст молитвы — раскрывается прямо в «Закладках»
      createdAt: Date.now(),
    });
    trackEvent("prayer_bookmark", { state: added ? "1" : "0" });
    toast(added ? "Молитва сохранена — в «Слове» → «Закладки»" : "Молитва убрана из избранного");
    setBmTick((t) => t + 1);
  };

  const closeReading = () => {
    setReading(null);
    setIdx(0);
    setShowList(false);
  };

  /* ── Чтение правила ── */
  if (reading) {
    const item = reading.rule.items[idx];
    const isLast = idx >= reading.rule.items.length - 1;
    return (
      <div className="px-4 py-4 pb-8 animate-fade-up">
        <button
          onClick={closeReading}
          className="pr-btn pr-btn-secondary mb-3 !min-h-[38px] !px-3 !text-[0.74rem]"
        >
          <ChevronLeft size={14} /> К правилу
        </button>

        <div className="orn-card px-4 py-4 mb-3">
          <div className="text-center mb-2">
            <div className="pr-display text-[1.05rem]" style={{ color: "var(--an-ink)" }}>
              {reading.rule.title}
            </div>
            <div className="pr-serif text-[0.66rem]" style={{ color: "var(--an-ink-soft)" }}>
              Молитва {idx + 1} из {reading.rule.items.length} · {reading.rule.subtitle}
            </div>
          </div>
          {/* Сохранить молитву в избранное (1.6.8) */}
          {item && (
            <div className="flex justify-end mb-1">
              <button
                onClick={() =>
                  togglePrayerBookmark(
                    `prayer:${reading.kind}:${idx}`,
                    item.title || reading.rule.title,
                    item.body
                  )
                }
                className="pr-serif text-[0.66rem] flex items-center gap-1 px-2.5 py-1 rounded-lg transition-colors hover:bg-black/5"
                style={{ color: isSaved(`prayer:${reading.kind}:${idx}`) ? "var(--an-accent)" : "var(--an-ink-soft)" }}
                aria-pressed={isSaved(`prayer:${reading.kind}:${idx}`)}
              >
                {isSaved(`prayer:${reading.kind}:${idx}`) ? (
                  <BookmarkCheck size={13} />
                ) : (
                  <Bookmark size={13} />
                )}
                {isSaved(`prayer:${reading.kind}:${idx}`) ? "В избранном" : "В избранное"}
              </button>
            </div>
          )}
          <OrnamentDivider className="mb-3" />

          {item ? (
            <div className="animate-fade-up">
              <div className="pr-display text-[0.8rem] mb-2 text-center" style={{ color: "var(--an-ink)" }}>
                {item.title}
              </div>
              <p
                className="pr-read text-[0.98rem] leading-[1.8] text-center"
                style={{ color: "var(--an-ink)" }}
              >
                {item.body}
              </p>
              {item.note && (
                <p
                  className="pr-serif italic text-[0.7rem] leading-relaxed mt-3 text-center"
                  style={{ color: "var(--an-ink-soft)" }}
                >
                  {item.note}
                </p>
              )}
              <div className="flex items-center justify-center gap-1.5 mt-3">
                {reading.rule.items.map((_, i) => (
                  <button
                    key={i}
                    aria-label={`Молитва ${i + 1}`}
                    onClick={() => setIdx(i)}
                    className="p-0.5"
                  >
                    <span
                      className="block w-1.5 h-1.5 rounded-full transition-all"
                      style={{
                        background: i === idx ? "var(--an-accent)" : "var(--an-line-strong)",
                        transform: i === idx ? "scale(1.35)" : "none",
                      }}
                    />
                  </button>
                ))}
              </div>

              {/* Весь список молитв правила — правило видно целиком, а не по одной */}
              <button
                onClick={() => setShowList((s) => !s)}
                className="pr-serif text-[0.7rem] mx-auto mt-3 flex items-center gap-1 px-3 py-1.5 rounded-lg transition-colors hover:bg-black/5"
                style={{ color: "var(--an-ink-soft)" }}
                aria-expanded={showList}
              >
                {showList ? "Скрыть список молитв" : "Все молитвы правила"}
                <ChevronDown size={13} style={{ transform: showList ? "rotate(180deg)" : "none", transition: "transform .15s" }} />
              </button>
              {showList && (
                <ol className="mt-2 text-left animate-fade-up">
                  {reading.rule.items.map((it, i) => (
                    <li key={i}>
                      <button
                        onClick={() => setIdx(i)}
                        className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-left transition-colors hover:bg-black/5"
                        style={{ color: i === idx ? "var(--an-accent)" : "var(--an-ink)" }}
                      >
                        <span
                          className="pr-serif text-[0.62rem] w-4 shrink-0 text-right"
                          style={{ color: "var(--an-ink-faint)" }}
                        >
                          {i + 1}
                        </span>
                        <span className="pr-serif text-[0.74rem] leading-snug">{it.title}</span>
                      </button>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          ) : null}
        </div>

        <div className="flex gap-2">
          {idx > 0 && (
            <button
              onClick={() => setIdx((i) => Math.max(0, i - 1))}
              className="pr-btn pr-btn-secondary !min-h-[46px] !px-3"
              aria-label="Предыдущая молитва"
            >
              <ChevronLeft size={15} /> Назад
            </button>
          )}
          {!isLast && (
            <button
              onClick={() => setIdx((i) => i + 1)}
              className="pr-btn pr-btn-secondary flex-1"
            >
              Дальше
            </button>
          )}
          <button
            onClick={() => {
              trackEvent("prayer_complete", { kind: reading.kind });
              onComplete(reading.kind);
              closeReading();
            }}
            className="pr-btn flex-1 pr-btn-accent"
          >
            <Flame size={14} /> Молюсь
          </button>
        </div>
      </div>
    );
  }

  /* ── Молитва по нужде ── */
  if (need) {
    return (
      <div className="px-4 py-4 pb-8 animate-fade-up">
        <button
          onClick={() => setNeed(null)}
          className="pr-btn pr-btn-secondary mb-3 !min-h-[38px] !px-3 !text-[0.74rem]"
        >
          <ChevronLeft size={14} /> К молитвам
        </button>
        <div className="orn-card px-4 py-4">
          <div className="text-center mb-2">
            <div className="pr-display text-[1.05rem]" style={{ color: "var(--an-ink)" }}>
              {need.title}
            </div>
            {need.subtitle && (
              <div className="pr-serif text-[0.66rem]" style={{ color: "var(--an-ink-soft)" }}>
                {need.subtitle}
              </div>
            )}
          </div>
          {/* Сохранить молитву по нужде в избранное (1.6.8) */}
          <div className="flex justify-end mb-1">
            <button
              onClick={() =>
                togglePrayerBookmark(
                  `prayer:need:${need.title}`,
                  need.title,
                  need.items.map((it) => it.body).join("\n\n")
                )
              }
              className="pr-serif text-[0.66rem] flex items-center gap-1 px-2.5 py-1 rounded-lg transition-colors hover:bg-black/5"
              style={{ color: isSaved(`prayer:need:${need.title}`) ? "var(--an-accent)" : "var(--an-ink-soft)" }}
              aria-pressed={isSaved(`prayer:need:${need.title}`)}
            >
              {isSaved(`prayer:need:${need.title}`) ? (
                <BookmarkCheck size={13} />
              ) : (
                <Bookmark size={13} />
              )}
              {isSaved(`prayer:need:${need.title}`) ? "В избранном" : "В избранное"}
            </button>
          </div>
          <OrnamentDivider className="mb-3" />
          {need.items.map((it, i) => (
            <div key={i} className="mb-4 last:mb-0">
              <div className="pr-display text-[0.78rem] mb-1.5 text-center" style={{ color: "var(--an-ink)" }}>
                {it.title}
              </div>
              <p className="pr-read text-[0.96rem] leading-[1.8] text-center" style={{ color: "var(--an-ink)" }}>
                {it.body}
              </p>
              {it.note && (
                <p className="pr-serif italic text-[0.68rem] mt-2 text-center" style={{ color: "var(--an-ink-soft)" }}>
                  {it.note}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  }

  /* ── Список ── */
  return (
    <div className="px-4 py-4 pb-8 animate-fade-up">
      {/* Счётчик */}
      <PhotoBanner
        src="/images/interior.jpg"
        alt="Иконостас храма при свечах"
        strength="soft"
        className="px-4 py-3.5 mb-4"
        contentClassName="flex items-center gap-3"
      >
        <span
          className="w-11 h-11 rounded-xl flex items-center justify-center shrink-0"
          style={{ background: "rgba(255,255,255,.12)", color: "#ffffff" }}
        >
          <Flame size={20} />
        </span>
        <div className="flex-1">
          <div className="pr-display text-[1.12rem] text-white">
            {streak > 0 ? `Вы молитесь ${streak} ${dayPlural(streak)}` : "Начните сегодня"}
          </div>
          <div className="text-[0.68rem] text-[rgba(255,255,255,.72)]">
            Мягкий счётчик — без соревнования, только для радости постоянства
          </div>
        </div>
      </PhotoBanner>

      {/* Переключатель */}
      <div
        className="grid grid-cols-2 rounded-xl p-1 mb-4"
        style={{ background: "var(--an-tile)", border: "1px solid var(--an-line)" }}
      >
        {(
          [
            { id: "rule" as const, label: "Правило" },
            { id: "needs" as const, label: "Молитвы по нуждам" },
          ]
        ).map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className="pr-serif font-bold text-[0.76rem] py-2 rounded-lg transition-all"
            style={{
              background: tab === t.id ? "var(--an-ink)" : "transparent",
              color: tab === t.id ? "var(--an-bg)" : "var(--an-ink-soft)",
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "rule" ? (
        <div className="flex flex-col gap-2.5 animate-fade-up">
          <button
            onClick={() => {
              trackEvent("prayer_reader_open", { kind: "morning" });
              setReading({ rule: morningRule, kind: "morning" });
            }}
            className="orn-card w-full text-left px-3.5 py-3 transition-all hover:shadow-lg"
          >
            <div className="flex items-center justify-between mb-1">
              <span className="pr-display text-[0.9rem]" style={{ color: "var(--an-ink)" }}>
                {morningRule.title}
              </span>
              <span
                className="pr-serif text-[0.64rem] px-2 py-0.5 rounded-full"
                style={{ background: "var(--an-tile)", color: "var(--an-ink-soft)" }}
              >
                {morningRule.items.length} молитв
              </span>
            </div>
            <div className="pr-serif text-[0.7rem]" style={{ color: "var(--an-ink-soft)" }}>
              {level === "beginner" ? "Отче наш, псалом 50, Символ веры и другие — читайте не спеша" : morningRule.subtitle}
            </div>
          </button>

          <button
            onClick={() => {
              trackEvent("prayer_reader_open", { kind: "evening" });
              setReading({ rule: eveningRule, kind: "evening" });
            }}
            className="orn-card w-full text-left px-3.5 py-3 transition-all hover:shadow-lg"
          >
            <div className="flex items-center justify-between mb-1">
              <span className="pr-display text-[0.9rem]" style={{ color: "var(--an-ink)" }}>
                {eveningRule.title}
              </span>
              <span
                className="pr-serif text-[0.64rem] px-2 py-0.5 rounded-full"
                style={{ background: "var(--an-tile)", color: "var(--an-ink-soft)" }}
              >
                {eveningRule.items.length} молитв
              </span>
            </div>
            <div className="pr-serif text-[0.7rem]" style={{ color: "var(--an-ink-soft)" }}>
              {eveningRule.subtitle}: молитва Златоуста, ангелу хранителю, молитва перед сном
            </div>
          </button>

          <button
            onClick={() => toast("Напоминания приходят в ОК: утро 7:00, вечер 21:00 — включаются после публикации")}
            className="orn-card-soft flex items-center gap-3 px-3.5 py-3 text-left"
          >
            <Bell size={16} style={{ color: "var(--an-ink)" }} />
            <span className="pr-serif text-[0.74rem]" style={{ color: "var(--an-ink)" }}>
              Напоминание: утро 7:00 · вечер 21:00
            </span>
          </button>
        </div>
      ) : (
        <div className="animate-fade-up">
          <SectionTitle className="mb-2">О чём молитесь сегодня?</SectionTitle>
          <div className="grid grid-cols-2 gap-2">
            {prayerNeeds.map((n) => (
              <button
                key={n.id}
                onClick={() => setNeed(n.prayer)}
                className="orn-card-soft flex items-center gap-2 px-3 py-2.5 text-left transition-all hover:shadow-md"
              >
                <HeartHandshake size={15} style={{ color: "var(--an-ink)" }} />
                <span className="pr-serif text-[0.72rem]" style={{ color: "var(--an-ink)" }}>
                  {n.label}
                </span>
              </button>
            ))}
          </div>
          <p className="pr-read italic text-[0.74rem] mt-3 text-center" style={{ color: "var(--an-ink-soft)" }}>
            «Молитесь друг за друга» (Иак. 5:16)
          </p>
        </div>
      )}
    </div>
  );
}
