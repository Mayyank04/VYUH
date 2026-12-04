import { describe, it, expect, afterEach, vi } from "vitest";
import { getApiBase } from "../src/lib/api";

describe("API Client Base URL Validation", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("throws in production if NEXT_PUBLIC_API_URL is missing", () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("NEXT_PUBLIC_API_URL", "");
    expect(() => getApiBase()).toThrow(/NEXT_PUBLIC_API_URL is not configured/);
  });

  it("rejects non-HTTP/HTTPS or malformed URLs", () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("NEXT_PUBLIC_API_URL", "ftp://invalid.example");
    expect(() => getApiBase()).toThrow(/http:\/\/ or https:\/\//);

    vi.stubEnv("NEXT_PUBLIC_API_URL", "not-a-valid-url");
    expect(() => getApiBase()).toThrow(/valid absolute HTTP\/HTTPS URL/);
  });

  it("normalizes valid HTTPS backend URL by stripping trailing slash", () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("NEXT_PUBLIC_API_URL", "https://api.vyuh-demo.example/");
    expect(getApiBase()).toBe("https://api.vyuh-demo.example");
  });
});
