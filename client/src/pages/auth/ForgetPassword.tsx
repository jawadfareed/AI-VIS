// ForgetPassword.tsx
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { motion, AnimatePresence } from "framer-motion";
import {
  Video,
  ArrowLeft,
  Mail,
  AlertCircle,
  CheckCircle,
  Menu,
  X,
} from "lucide-react";
import { Button } from "../../components/ui/Button";
import { MobileSideMenu } from "../../components/SideMenu/MobileSideMenu";
import { Toaster } from "react-hot-toast";

interface ForgetPasswordForm {
  email: string;
}

export function ForgetPassword() {
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, []);

  useEffect(() => {
    // Prevent body scroll when mobile menu is open
    if (mobileMenuOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "unset";
    }
    return () => {
      document.body.style.overflow = "unset";
    };
  }, [mobileMenuOpen]);

  const [isLoading, setIsLoading] = useState(false);
  const [emailSent, setEmailSent] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgetPasswordForm>();

  const handleNavigation = (path: string) => {
    navigate(path);
    setMobileMenuOpen(false);
  };

  const onSubmit = async (data: ForgetPasswordForm) => {
    navigate("/ResetPassword");
    // setIsLoading(true);
    // try {
    //   await api.post("/api/auth/password-reset-request/", {
    //     email: data.email,
    //   });

    //   setEmailSent(true);
    //   toast.success("Reset link sent! Please check your email");
    // } catch (err) {
    //   let errorMessage = "Failed to send reset link. Please try again.";
    //   if (axios.isAxiosError(err) && err.response?.status === 404) {
    //     errorMessage = "No account found with this email";
    //   }
    //   toast.error(errorMessage);
    //   console.error("Password reset request error:", err);
    // } finally {
    //   setIsLoading(false);
    // }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-white text-gray-800 flex flex-col overflow-x-hidden">
      <Toaster position="top-right" />

      {/* Header with Mobile Menu */}
      <motion.header
        initial={{ y: -100 }}
        animate={{ y: 0 }}
        transition={{ type: "spring", stiffness: 120, damping: 20 }}
        className="fixed w-full bg-white/95 backdrop-blur-md py-4 z-50 shadow-md border-b border-blue-100"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center">
          {/* Mobile Menu Button - Left Side */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 rounded-lg hover:bg-blue-50 transition-colors"
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? (
              <X className="w-6 h-6 text-gray-700" />
            ) : (
              <Menu className="w-6 h-6 text-gray-700" />
            )}
          </button>

          {/* Desktop Navigation - Center */}
          <nav className="hidden md:flex gap-8 items-center">
            {["Home", "How It Works", "Pricing", "Contact Us"].map(
              (label, i) => (
                <motion.button
                  key={i}
                  onClick={() =>
                    navigate(
                      label === "Home"
                        ? "/"
                        : label === "How It Works"
                        ? "/about"
                        : label === "Pricing"
                        ? "/pricing"
                        : "/contact"
                    )
                  }
                  className="text-gray-600 hover:text-blue-600 font-medium relative after:block after:absolute after:bottom-0 after:left-0 after:w-0 after:h-0.5 after:bg-blue-600 hover:after:w-full hover:after:transition-width after:transition-all"
                >
                  {label}
                </motion.button>
              )
            )}
            <div className="flex gap-4">
              <Button
                onClick={() => navigate("/signup")}
                className="bg-blue-600 text-white px-5 py-2 hover:bg-blue-700 shadow-md shadow-blue-200"
              >
                Sign Up
              </Button>
            </div>
          </nav>

          {/* Logo - Right Side */}
          <div className="flex items-center gap-2">
            <div className="bg-blue-600 p-2 rounded-lg">
              <Video className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-xl sm:text-2xl font-bold bg-gradient-to-r from-blue-700 to-blue-500 bg-clip-text text-transparent">
              AI-VIS
            </h1>
          </div>
        </div>
      </motion.header>

      {/* Mobile Side Menu */}
      <MobileSideMenu
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
        onNavigate={navigate}
        navigationItems={[
          { label: "Home", path: "/" },
          { label: "How It Works", path: "/about" },
          { label: "Pricing", path: "/pricing" },
          { label: "Contact Us", path: "/contact" },
        ]}
        actionButtons={[
          { label: "Sign Up", path: "/signup", variant: "default" },
        ]}
      />

      <div className="flex-1 flex flex-col pt-20 sm:pt-24">
        <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 flex flex-col md:flex-row gap-8 md:gap-12 items-center">
          {/* Left Column: Back to login & info text */}
          <div className="md:w-1/2 space-y-6 sm:space-y-8 w-full">
            <motion.button
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              className="flex items-center text-blue-600 hover:text-blue-800 transition-colors text-sm sm:text-base"
              onClick={() => navigate("/login")}
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back to login
            </motion.button>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="space-y-4 sm:space-y-6"
            >
              <div className="inline-block px-4 py-1 rounded-full bg-blue-100 text-blue-700 font-medium text-xs sm:text-sm">
                Password Recovery
              </div>
              <h1 className="text-3xl sm:text-4xl md:text-5xl font-bold text-gray-900">
                Forgot your
                <span className="block text-blue-700 mt-2">password?</span>
              </h1>
              <p className="text-base sm:text-lg text-gray-600 max-w-md">
                No worries! Enter your email address and we'll send you a link
                to reset your password.
              </p>

              <div className="pt-2 sm:pt-4">
                <div className="flex flex-col gap-3 sm:gap-4">
                  {[
                    "Secure password reset process",
                    "Quick email verification",
                    "Easy password recovery",
                  ].map((feature, i) => (
                    <div key={i} className="flex items-center gap-2.5 sm:gap-3">
                      <div className="w-5 h-5 sm:w-6 sm:h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                        <CheckCircle className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-blue-600" />
                      </div>
                      <span className="text-sm sm:text-base text-gray-700">
                        {feature}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          </div>

          {/* Right Column: Forget Password Form */}
          <div className="md:w-1/2 w-full">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-white rounded-2xl shadow-xl border border-gray-100 p-5 sm:p-8 w-full max-w-md mx-auto"
            >
              {!emailSent ? (
                <>
                  <div className="mb-6 sm:mb-8 text-center">
                    <h2 className="text-xl sm:text-2xl font-bold text-gray-900">
                      Reset Password
                    </h2>
                    <p className="mt-2 text-sm sm:text-base text-gray-600">
                      Enter your registered email to receive reset instructions
                    </p>
                  </div>

                  <form
                    className="space-y-5 sm:space-y-6"
                    onSubmit={handleSubmit(onSubmit)}
                  >
                    {/* Email Field */}
                    <div>
                      <label
                        htmlFor="email"
                        className="block text-xs sm:text-sm font-medium text-gray-700 mb-1"
                      >
                        Email address
                      </label>
                      <div className="relative">
                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                          <Mail className="h-4 w-4 sm:h-5 sm:w-5 text-gray-400" />
                        </div>
                        <input
                          {...register("email", {
                            required: "Email is required",
                            pattern: {
                              value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
                              message: "Invalid email address",
                            },
                          })}
                          type="email"
                          placeholder="you@example.com"
                          className="pl-9 sm:pl-10 block w-full border border-gray-200 rounded-lg py-2.5 sm:py-3 px-3 sm:px-4 text-sm sm:text-base focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 text-gray-900 bg-white"
                        />
                      </div>
                      {errors.email && (
                        <p className="mt-1 text-xs sm:text-sm text-red-600">
                          {errors.email.message}
                        </p>
                      )}
                    </div>

                    <div className="pt-2">
                      <Button
                        type="submit"
                        className="w-full bg-blue-700 text-white py-2.5 sm:py-3 px-4 rounded-lg text-sm sm:text-base transition-all duration-300 hover:bg-blue-800 shadow-md shadow-blue-200/50 flex items-center justify-center"
                        disabled={isLoading}
                      >
                        {isLoading ? "Sending..." : "Send Reset Link"}
                      </Button>
                    </div>
                  </form>
                </>
              ) : (
                <div className="text-center py-4 sm:py-6">
                  <div className="w-14 h-14 sm:w-16 sm:h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-3 sm:mb-4">
                    <CheckCircle className="h-7 w-7 sm:h-8 sm:w-8 text-green-600" />
                  </div>
                  <h3 className="text-lg sm:text-xl font-bold text-gray-900 mb-2">
                    Email Sent!
                  </h3>
                  <p className="text-sm sm:text-base text-gray-600 mb-5 sm:mb-6">
                    We've sent a password reset link to your email address.
                    Please check your inbox and follow the instructions.
                  </p>
                  <div className="space-y-3">
                    <button
                      onClick={() => setEmailSent(false)}
                      className="text-blue-600 hover:text-blue-800 font-medium text-xs sm:text-sm"
                    >
                      Didn't receive the email? Try again
                    </button>
                    <div className="block">
                      <button
                        onClick={() => navigate("/login")}
                        className="text-gray-500 hover:text-gray-700 font-medium text-xs sm:text-sm"
                      >
                        Return to login
                      </button>
                    </div>
                  </div>
                </div>
              )}

              <div className="mt-6 sm:mt-8 text-center text-xs sm:text-sm text-gray-500">
                <p>
                  Remember your password?{" "}
                  <button
                    onClick={() => navigate("/login")}
                    className="font-medium text-blue-600 hover:text-blue-800"
                  >
                    Sign in here
                  </button>
                </p>
              </div>
            </motion.div>
          </div>
        </div>
      </div>

      {/* Security Notice */}
      <div className="bg-gray-50 border-t border-gray-200 py-6 sm:py-8 mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row justify-between items-center gap-4">
          <div className="flex items-center gap-2 sm:gap-3 text-center md:text-left">
            <AlertCircle className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 flex-shrink-0" />
            <p className="text-xs sm:text-sm text-gray-600">
              Reset links are valid for 30 minutes and can only be used once for
              your security.
            </p>
          </div>
          <div className="flex items-center gap-4 sm:gap-6">
            <a
              href="#"
              className="text-xs sm:text-sm text-gray-600 hover:text-blue-600"
            >
              Privacy Policy
            </a>
            <a
              href="#"
              className="text-xs sm:text-sm text-gray-600 hover:text-blue-600"
            >
              Terms of Service
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
