export function getSelectedCalendarIds(
    calendarsParam: string | null,
    availableCalendarIds: number[],
): number[] {

    if (calendarsParam === null)
        return availableCalendarIds;

    if (calendarsParam.trim() === "")
        return [];

    const selectedCalendarIds = calendarsParam
            .split(",")
            .map((id) => Number(id.trim()))
            .filter((id) => Number.isInteger(id));

    const availableSet = new Set(availableCalendarIds);
    const validCalendarIds = selectedCalendarIds.filter((id) =>
    availableSet.has(id)
    );
    return [...new Set(validCalendarIds)];
}