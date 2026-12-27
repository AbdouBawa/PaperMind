/**
 * Aussehen von FullCalendar 7 in unseren Farben. Grundlage ist die shadcn-Vorlage von FullCalendar (MIT-Lizenz), wie sie
 * in der Lernplattform eingebaut ist, gekürzt auf Monat, Woche und Liste.
 */

import type { CalendarOptions, DayCellInfo, EventDisplayInfo } from "@fullcalendar/react";
import { cn } from "@/lib/cn";

const TINY = "text-[0.6875rem]/[1.090909]";
const LINE = "border border-line";
const textSize = (info: { isNarrow: boolean }) => (info.isNarrow ? TINY : "text-[0.8rem]");

const dayCell = (info: DayCellInfo) =>
  cn(
    "flex flex-row items-center justify-center whitespace-nowrap rounded-full",
    info.isNarrow ? `m-px h-5 min-w-5 ${TINY}` : "m-1.5 h-6 min-w-6 px-1 text-sm",
    info.isToday && "bg-accent font-semibold text-on-accent",
    info.isOther && "text-faint",
  );

const rowEvent = (info: EventDisplayInfo) =>
  cn("mb-px border-y", info.isStart && "ms-px rounded-s-sm border-s", info.isEnd && "me-px rounded-e-sm border-e");

const rowOptions: CalendarOptions = {
  listItemEventClass: (info) => cn("mb-px rounded-sm p-px hover:bg-raised", info.isNarrow ? "mx-px" : "mx-0.5"),
  listItemEventBeforeClass: (info) => cn("border-4", info.isNarrow ? "ms-0.5" : "ms-1"),
  listItemEventInnerClass: (info) => cn("py-0.5", textSize(info)),
  listItemEventTimeClass: "shrink-1 overflow-hidden whitespace-nowrap ps-1",
  listItemEventTitleClass: "shrink-100 overflow-hidden whitespace-nowrap px-1 font-semibold",
  rowMoreLinkClass: "mx-0.5 mb-px rounded-sm hover:bg-raised",
  rowMoreLinkInnerClass: (info) => cn("px-1 py-0.5", textSize(info)),
};

export const calendarTheme: CalendarOptions = {
  eventShortHeight: 50,
  eventClass: "cursor-pointer",
  listItemEventClass: "items-center",
  listItemEventBeforeClass: "rounded-full border-(--fc-event-color)",
  listItemEventInnerClass: "flex flex-row items-center",
  blockEventClass: "group relative border-transparent bg-(--fc-event-color) hover:opacity-85",
  blockEventInnerClass: "text-(--fc-event-contrast-color)",
  blockEventTimeClass: "overflow-hidden whitespace-nowrap",
  blockEventTitleClass: "overflow-hidden whitespace-nowrap",
  rowEventClass: rowEvent,
  rowEventInnerClass: (info) => cn("flex flex-row items-center py-0.5", textSize(info)),
  rowEventTimeClass: "shrink-1 ps-1 font-semibold",
  rowEventTitleClass: (info) => cn("shrink-100", info.isNarrow ? "px-0.5" : "px-1"),
  columnEventClass: (info) =>
    cn("border-x", info.isStart && "rounded-t-sm border-t", info.isEnd && "mb-px rounded-b-sm border-b"),
  columnEventInnerClass: (info) =>
    cn("flex", info.isShort ? "flex-row items-center gap-1 p-1" : "flex-col px-1.5 py-1", textSize(info)),
  columnEventTimeClass: "order-1 shrink-100",
  columnEventTitleClass: "shrink-1 font-semibold",
  moreLinkInnerClass: "overflow-hidden whitespace-nowrap",
  dayHeaderAlign: "center",
  dayHeaderClass: "justify-center",
  dayHeaderInnerClass: (info) => cn("p-1.5 text-muted", info.isToday && "font-semibold text-ink", textSize(info)),
  dayHeaderRowClass: LINE,
  dayRowClass: LINE,
  dayCellClass: (info) => cn(LINE, info.isToday && "bg-surface"),
  dayCellTopClass: (info) => cn("flex flex-row", info.isNarrow ? "justify-end" : "justify-center"),
  dayCellTopInnerClass: dayCell,
  dayCellInnerClass: (info) => cn(info.inPopover && "p-2"),
  dayLaneClass: (info) => cn(LINE, info.isToday && "bg-surface"),
  dayLaneInnerClass: "mx-0.5",
  dayNarrowWidth: 100,
  slotLaneClass: (info) => cn(LINE, info.isMinor && "border-dotted"),
  popoverFormat: { day: "numeric", weekday: "short" },
  popoverClass: "z-30 m-1 min-w-60 overflow-hidden rounded-lg border border-line-strong bg-pop text-ink shadow-lg",
  popoverCloseClass: "absolute end-2 top-2 flex size-8 items-center justify-center rounded-full hover:bg-raised",
  inlineWeekNumberClass: (info) =>
    cn(
      "absolute flex flex-row items-center whitespace-nowrap rounded-full bg-raised text-muted",
      info.isNarrow ? `start-0 top-0.5 h-4 px-0.5 ${TINY}` : "start-1 top-1.5 h-6 px-2 text-[0.8rem]",
    ),
  nowIndicatorLineClass: "-m-px border-1 border-danger",
  nowIndicatorDotClass: "-m-[6px] size-0 rounded-full border-6 border-danger",
  listDayClass: (info) => cn("flex flex-row items-start", !info.isLast && "border-b border-line"),
  listDayFormat: { day: "numeric", month: "short" },
  listDayAltFormat: { weekday: "short" },
  listDayHeaderClass: "flex min-h-11 w-24 shrink-0 flex-col p-2",
  listDayHeaderInnerClass: (info) => cn(info.level ? "text-[0.8rem] text-muted" : "font-semibold"),
  listDayBodyClass: "min-w-0 grow gap-1 py-1.5",
  views: {
    dayGrid: rowOptions,
    timeGrid: {
      ...rowOptions,
      weekNumberHeaderClass: "items-center justify-end",
      weekNumberHeaderInnerClass: "m-1 rounded-full bg-raised px-2 text-[0.8rem] text-muted",
      allDayHeaderClass: "items-center justify-end",
      allDayHeaderInnerClass: "m-2 text-end text-[0.8rem] text-muted",
      allDayDividerClass: "border-b border-line",
      slotHeaderClass: (info) => cn("w-2 justify-end self-end", LINE, info.isMinor && "border-dotted"),
      slotHeaderInnerClass: (info) =>
        cn("num relative -top-4 mx-2 my-2 text-[0.8rem] text-muted", info.isFirst && "hidden"),
      slotHeaderDividerClass: "border-e border-line",
    },
    list: {
      listItemEventClass: "min-h-11 gap-2 rounded-lg p-2 hover:bg-raised",
      listItemEventBeforeClass: "mx-1 border-5",
      listItemEventInnerClass: "min-w-0 flex-wrap gap-x-3 text-[0.933rem]",
      listItemEventTimeClass: "num shrink-0 text-muted",
      listItemEventTitleClass: "min-w-0 break-words",
      noEventsClass: "flex grow flex-col items-center justify-center border border-line",
      noEventsInnerClass: "py-12 text-muted",
    },
  },
};
