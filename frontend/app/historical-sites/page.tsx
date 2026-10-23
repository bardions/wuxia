import { HistoricalSitesScreen } from "@/components/sites/historical-sites-screen";
import { notFound } from "next/navigation";

export default function HistoricalSitesRoute() {
  if (process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED !== "true") notFound();
  return <HistoricalSitesScreen />;
}
