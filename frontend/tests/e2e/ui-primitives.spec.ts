import { expect, test } from "@playwright/test";
import { cn } from "../../lib/utils";

test("cn resolves conflicting Tailwind utility classes", () => {
  expect(cn("px-3 py-1", "px-5")).toBe("py-1 px-5");
  expect(cn("bg-red-500", "bg-blue-500")).toBe("bg-blue-500");
  expect(cn("text-sm", "text-lg")).toBe("text-lg");
});