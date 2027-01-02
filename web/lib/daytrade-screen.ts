import screen from "./daytrade-screen.json";

/** Which day-trading systems are archived, and why. A rule stays under observation only if it beat QQQ
 *  in both periods and its lead is not mostly luck. */
export const dayScreen = (slug: string) => (screen as Record<string, { archived: boolean; reason: string }>)[slug];
export const dayArchived = (slug: string) => dayScreen(slug)?.archived ?? false;
