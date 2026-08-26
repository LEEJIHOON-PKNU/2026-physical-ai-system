import { CareHome } from "@/components/care/CareHome";
import { Landing } from "@/components/care/Landing";
import { currentMember } from "@/server/auth";

export default async function Home() {
  const m = await currentMember();
  return m ? <CareHome /> : <Landing />;
}
