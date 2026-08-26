import { redirect } from "next/navigation";
import { currentMember } from "@/server/auth";
import { AccountPanel } from "@/components/care/AccountPanel";

export default async function AccountPage() {
  if (!(await currentMember())) redirect("/login");
  const base = process.env.GS_PUBLIC_URL || "";
  return <AccountPanel ingestBase={base} />;
}
