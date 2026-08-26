import { NextResponse } from "next/server";
import { currentMember } from "./auth";
import type { Member } from "./db";

export const json = (data: unknown, status = 200) => NextResponse.json(data as object, { status });
export const bad = (error: string, status = 400) => NextResponse.json({ error }, { status });

export async function requireMember(): Promise<Member | null> {
  return currentMember();
}

export function fieldsOf(body: Record<string, unknown>, keys: string[]): Record<string, string> {
  const out: Record<string, string> = {};
  for (const k of keys) if (typeof body[k] === "string") out[k] = (body[k] as string).trim();
  return out;
}
