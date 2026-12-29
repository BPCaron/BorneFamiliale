import { describe, it, expect } from "vitest";
import {
    getAllDayEventSpan,
    getAllDayEventLayout,
} from "./allDayLayout";
import { getWeekDays } from "./dates";
import type { CalendarEvent } from "~/types/calendar";

const baseEvent: CalendarEvent = {
    id: 1,
    calendar: 1,
    title: "Événement test",
    location: "",
    description: "",
    start: null,
    end: null,
    start_date: "2026-12-28",
    end_date: "2026-12-29",
    is_all_day: true,
    is_recurring: false,
    recurrence_id: "",
};

const days = getWeekDays("2026-12-28");

describe("getAllDayEventSpan", () => {

    it.each([
        [baseEvent, { startIndex: 0, span: 1 }],
        [    
            {
                ...baseEvent,
                start_date: "2026-12-29",
                end_date: "2027-01-01",
            },
            { startIndex: 1, span: 3 },
        ],
        [    
            {
                ...baseEvent,
                start_date: "2026-12-25",
                end_date: "2026-12-30",
            },
            { startIndex: 0, span: 2 },
        ],
        [    
            {
                ...baseEvent,
                start_date: "2027-01-02",
                end_date: "2027-01-06",
            },
            { startIndex: 5, span: 2 },
        ],
        [    
            {
                ...baseEvent,
                start_date: "2026-12-20",
                end_date: "2026-12-23",
            },
            null,
        ],
        [    
            {
                ...baseEvent,
                start_date: "2026-12-20",
                end_date: "2027-01-10",
            },
            { startIndex: 0, span: 7 },
        ],    
        [    
            {
                ...baseEvent,
                start_date: "2027-01-05",
                end_date: "2027-01-06",
            },
            null,
        ],   
        [    
            {
                ...baseEvent,
                start_date: "2026-12-27",
                end_date: "2026-12-28",
            },
            null,
        ],          
        [    
            {
                ...baseEvent,
                start_date: "2027-01-04",
                end_date: "2027-01-05",
            },
            null,
        ],   
        [    
            {
                ...baseEvent,
                start_date: "2026-12-29",
                end_date: "2026-12-29",
            },
            null,
        ],    
    ])(
        "pour %j, retourne %j",
        (event, expected) => {
            const result = getAllDayEventSpan(event, days);

            expect(result).toEqual(expected);
        }
    );

});


describe("getAllDayEventLayout", () => {
    const secondEvent: CalendarEvent = {
        ...baseEvent,
        id: 2,
        start_date: "2027-01-02",
        end_date: "2027-01-03",
    };
    const thirdEvent: CalendarEvent = {
        ...baseEvent,
        id: 3,
        start_date: "2026-12-29",
        end_date: "2026-12-30",
    };
    const fourthEvent: CalendarEvent = {
        ...baseEvent,
        id: 4,
        start_date: "2026-12-28",
        end_date: "2026-12-30",
    };
    const fifthEvent: CalendarEvent = {
        ...baseEvent,
        id: 5,
        start_date: "2026-12-26",
        end_date: "2026-12-31",
    };
    const sixthEvent: CalendarEvent = {
        ...baseEvent,
        id: 6,
        start_date: "2026-12-26",
        end_date: "2026-12-30",
    };
    const seventhEvent: CalendarEvent = {
        ...baseEvent,
        id: 7,
        start_date: "2026-11-28",
        end_date: "2026-12-10"
    }
    const eighthEvent: CalendarEvent = {
        ...baseEvent,
        id: 8,
        is_all_day: false,
        start_date: null,
        end_date: null,
        start: "2026-12-28T12:00:00-05:00",
        end: "2026-12-28T13:00:00-05:00",
    };

    it.each([
        [[], []],
        [
            [baseEvent], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }]
        ], 
        [
            [baseEvent, secondEvent,], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }, 
            {
                event: secondEvent,
                startIndex: 5,
                span: 1,
                row: 0,
            }]
        ], 
        [
            [baseEvent, thirdEvent,], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }, 
            {
                event: thirdEvent,
                startIndex: 1,
                span: 1,
                row: 0,
            }]
        ], 
        [
            [baseEvent, fourthEvent],
            [
                {
                    event: fourthEvent,
                    startIndex: 0,
                    span: 2,
                    row: 0,
                },
                {
                    event: baseEvent,
                    startIndex: 0,
                    span: 1,
                    row: 1,
                },
            ],
        ],
        [
            [baseEvent, fourthEvent, thirdEvent],
            [
                {
                    event: fourthEvent,
                    startIndex: 0,
                    span: 2,
                    row: 0,
                },
                {
                    event: baseEvent,
                    startIndex: 0,
                    span: 1,
                    row: 1,
                },
                {
                    event: thirdEvent,
                    startIndex: 1,
                    span: 1,
                    row: 1,
                }
            ],
        ],
        [
            [baseEvent, fourthEvent, fifthEvent],
            [
                {
                    event: fifthEvent,
                    startIndex: 0,
                    span: 3,
                    row: 0,
                },
                {
                    event: fourthEvent,
                    startIndex: 0,
                    span: 2,
                    row: 1,
                },
                {
                    event: baseEvent,
                    startIndex: 0,
                    span: 1,
                    row: 2,
                },
            ],
        ],
        [
            [baseEvent, fourthEvent, sixthEvent],
            [
                {
                    event: fourthEvent,
                    startIndex: 0,
                    span: 2,
                    row: 0,
                },                
                {
                    event: sixthEvent,
                    startIndex: 0,
                    span: 2,
                    row: 1,
                },
                {
                    event: baseEvent,
                    startIndex: 0,
                    span: 1,
                    row: 2,
                },
            ],
        ],
        [
            [secondEvent,baseEvent,], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }, 
            {
                event: secondEvent,
                startIndex: 5,
                span: 1,
                row: 0,
            }]
        ], 
        [
            [seventhEvent,baseEvent,], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }, 
            ]
        ], 
        [
            [eighthEvent,baseEvent,], 
            [{
                event: baseEvent,
                startIndex: 0,
                span: 1,
                row: 0,
            }, 
            ]
        ], 
    ])(
        "pour %j, retourne %j", 
        (events, expected) => {
            expect(getAllDayEventLayout(events, days)).toEqual(expected);
        }
    );
});
