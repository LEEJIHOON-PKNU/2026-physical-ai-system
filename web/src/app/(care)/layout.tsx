import { CareProvider } from "@/lib/careContext";
import { CareNav } from "@/components/care/CareNav";
import { AlarmOverlay } from "@/components/care/AlarmOverlay";
import { DemoBadge } from "@/components/care/DemoPanel";
import { loadMe } from "@/server/view";

export default async function CareLayout({ children }: { children: React.ReactNode }) {
  const me = await loadMe();
  return (
    <CareProvider initial={me}>
      <CareNav signedIn={!!me} name={me?.profile.member.name ?? ""} />
      <main className="mx-auto w-full max-w-3xl px-4 pb-28 pt-4 md:pb-10">
        <DemoBadge />
        {children}
      </main>
      <AlarmOverlay />
    </CareProvider>
  );
}
