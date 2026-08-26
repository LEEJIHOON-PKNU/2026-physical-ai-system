import { redirect } from "next/navigation";
import { currentMember } from "@/server/auth";
import { HistoryPanel } from "@/components/care/HistoryPanel";

export default async function HistoryPage() {
  if (!(await currentMember())) redirect("/login");
  return <HistoryPanel />;
}
