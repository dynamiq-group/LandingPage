// Generated from sitekit/vocabulary.py by `python -m sitekit.export_ts`. Do not edit —
// regenerate with `make site-contracts` at the repo root.
//
// Arguments the executor adds to `{args.*}` before an action's steps run,
// looked up from adapter.json by the action's id (open_page → page_path).

export const EXECUTOR_ARGS: Readonly<Record<string, readonly string[]>> = {
  run_site_tool: ["current_path"],
};

/** The executor args that are a path: the entry's `path` without its leading "/". */
export const EXECUTOR_PATH_ARGS: readonly string[] = ["current_path"];

/** The value of {args.page_path} / {args.listing_path} for an entry's `path`. */
export function executorPathArg(path: string): string {
  return path.startsWith("/") ? path.slice(1) : path;
}

/** How {args.<name>} is written into a URL template: a path arg as it is (its
 * "/" separate segments), every other value through encodeURIComponent. */
export function executorArgValue(name: string, value: string): string {
  return EXECUTOR_PATH_ARGS.includes(name) ? value : encodeURIComponent(value);
}

/** The `name`s a field source `{from: "platform"}` reads (Shopify, through
 * shopify-common); lint rejects any other. */
export const PLATFORM_FIELDS = ["name", "price", "compare_at_price", "variant_id", "handle", "currency", "cart_count"] as const;
export type PlatformField = (typeof PLATFORM_FIELDS)[number];

/** The site platforms `{from: "platform"}` works on. */
export const PLATFORM_FIELD_PLATFORMS: readonly string[] = ["shopify"];
