import { z } from "zod";
import { budgetRanges, serviceOptions } from "@/content/site";

const serviceValues = serviceOptions.map((s) => s.value) as [string, ...string[]];

export const inquirySchema = z.object({
  name: z.string().trim().min(2, "Enter your name.").max(100, "Keep your name under 100 characters."),
  email: z.string().trim().max(200).email("Enter a valid email, like name@company.com."),
  company: z.string().trim().max(120, "Keep this under 120 characters.").optional().default(""),
  service: z.enum(serviceValues, { message: "Choose the service you need." }),
  budget: z
    .string()
    .optional()
    .default("")
    .refine((v) => v === "" || budgetRanges.includes(v), "Choose a budget range from the list."),
  message: z
    .string()
    .trim()
    .min(20, "Tell us a bit more: at least 20 characters about what you need.")
    .max(5000, "Keep the description under 5,000 characters."),
});

export type Inquiry = z.infer<typeof inquirySchema>;
export type InquiryField = keyof Inquiry;

/** Extra fields sent by the form for spam protection. */
export const antiSpamSchema = z.object({
  website: z.string().optional().default(""), // honeypot: must stay empty
  startedAt: z.number().optional(),
  turnstileToken: z.string().optional().default(""),
});
