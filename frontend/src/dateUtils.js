const INDIAN_DATE_FORMATTER = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
});

export function formatIndianDateTime(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "TBD";
  return INDIAN_DATE_FORMATTER.format(date);
}

export function getDeadlineStatus(isoString, nowMs = Date.now()) {
  const deadlineMs = new Date(isoString).getTime();
  if (Number.isNaN(deadlineMs)) {
    return { isClosed: false, label: "Upcoming", timestamp: Number.MAX_SAFE_INTEGER };
  }

  const diffMs = deadlineMs - nowMs;
  if (diffMs <= 0) {
    return { isClosed: true, label: "Closed", timestamp: deadlineMs };
  }

  const days = Math.ceil(diffMs / (1000 * 60 * 60 * 24));
  if (diffMs < 24 * 60 * 60 * 1000) {
    return { isClosed: false, label: "Less than 1 day left", timestamp: deadlineMs };
  }
  return {
    isClosed: false,
    label: days === 1 ? "1 day left" : `${days} days left`,
    timestamp: deadlineMs,
  };
}

export function sortHackathonsByDeadline(hackathons, nowMs = Date.now()) {
  return [...hackathons].sort((a, b) => {
    const aStatus = getDeadlineStatus(a.deadline, nowMs);
    const bStatus = getDeadlineStatus(b.deadline, nowMs);
    if (aStatus.isClosed !== bStatus.isClosed) {
      return aStatus.isClosed ? 1 : -1;
    }
    return aStatus.timestamp - bStatus.timestamp;
  });
}
