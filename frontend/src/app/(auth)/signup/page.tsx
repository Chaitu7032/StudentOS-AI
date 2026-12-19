"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { motion } from "framer-motion";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatAuthError } from "@/lib/api-client";
import { useBackendWarmup } from "@/lib/use-backend-warmup";
import { useAuthStore } from "@/stores/auth-store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/ui/logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";

const schema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters"),
  email: z.string().email("Please enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type FormData = z.infer<typeof schema>;

export default function SignupPage() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [error, setError] = useState("");
  const backendStatus = useBackendWarmup();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    setError("");
    try {
      const res = await api.signup(data);
      setAuth(res.access_token, res.user);
      router.push("/dashboard");
    } catch (e) {
      setError(
        formatAuthError(
          e,
          e instanceof ApiError ? e.status : null,
          "Signup failed. Please try again.",
        ),
      );
    }
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center p-4 bg-background">
      {/* Top right theme toggle */}
      <div className="absolute top-5 right-5 z-10">
        <ThemeToggle />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: "easeOut" }}
        className="w-full max-w-sm space-y-6"
      >
        {/* Brand Header */}
        <div className="flex flex-col items-center text-center space-y-3">
          <Link href="/" className="transition-transform hover:scale-105 active:scale-95">
            <Logo size={56} showText={false} />
          </Link>
          <div className="space-y-1">
            <h1 className="text-2xl font-semibold tracking-tight text-foreground">
              Create your account
            </h1>
            <p className="text-sm text-muted-foreground">
              Join StudentOS to elevate your daily learning
            </p>
          </div>
        </div>

        {/* Form Card */}
        <div className="rounded-2xl border border-border/80 bg-card p-6 shadow-sm">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="full_name" className="text-xs font-medium text-foreground">
                Full name
              </Label>
              <Input
                id="full_name"
                type="text"
                placeholder="Alex Johnson"
                autoComplete="name"
                className="h-10 text-sm"
                {...register("full_name")}
              />
              {errors.full_name && (
                <p className="text-xs text-destructive">{errors.full_name.message}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="email" className="text-xs font-medium text-foreground">
                Email address
              </Label>
              <Input
                id="email"
                type="email"
                placeholder="name@university.edu"
                autoComplete="email"
                className="h-10 text-sm"
                {...register("email")}
              />
              {errors.email && (
                <p className="text-xs text-destructive">{errors.email.message}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="password" className="text-xs font-medium text-foreground">
                Password
              </Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                autoComplete="new-password"
                className="h-10 text-sm"
                {...register("password")}
              />
              {errors.password && (
                <p className="text-xs text-destructive">{errors.password.message}</p>
              )}
            </div>

            {error && (
              <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                {error}
              </div>
            )}

            {backendStatus === "waking" && !error && (
              <div className="flex items-center gap-2 rounded-lg border border-border/80 bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
                <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" />
                <span>Waking up server (can take ~60s after inactivity)...</span>
              </div>
            )}

            <Button
              type="submit"
              className="w-full h-10 rounded-xl font-medium"
              disabled={isSubmitting}
            >
              {isSubmitting
                ? backendStatus === "waking"
                  ? "Waking server & creating account..."
                  : "Creating workspace..."
                : "Create account"}
            </Button>
          </form>

          <div className="mt-5 text-center text-xs text-muted-foreground border-t border-border/60 pt-4">
            Already have an account?{" "}
            <Link
              href="/login"
              className="font-medium text-foreground underline underline-offset-4 hover:text-primary transition-colors"
            >
              Sign in
            </Link>
          </div>
        </div>

        {/* Footer info */}
        <p className="text-center text-[11px] text-muted-foreground/60">
          StudentOS AI Learning Workspace &bull; Private & secure
        </p>
      </motion.div>
    </div>
  );
}
