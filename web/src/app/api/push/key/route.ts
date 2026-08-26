import { vapidPublicKey } from "@/server/push";
import { json } from "@/server/http";

export async function GET() {
  return json({ key: vapidPublicKey() });
}
