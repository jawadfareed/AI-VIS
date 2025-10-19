import { motion, AnimatePresence } from "framer-motion";
import { Video, X } from "lucide-react";
import { Button } from "../ui/Button";
import { useLocation } from "react-router-dom";
import { cn } from "../../lib/utils";

interface MobileSideMenuProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (path: string) => void;
  navigationItems?: Array<{ label: string; path: string }>;
  actionButtons?: Array<{
    label: string;
    path: string;
    variant?: "default" | "outline";
  }>;
}

export function MobileSideMenu({
  isOpen,
  onClose,
  onNavigate,
  navigationItems = [
    { label: "Home", path: "/" },
    { label: "About Us", path: "/about" },
    { label: "Pricing", path: "/pricing" },
    { label: "Contact Us", path: "/contact" },
  ],
  actionButtons = [
    {
      label: "Get Started",
      path: "/signup",
      variant: "default" as const,
    },
  ],
}: MobileSideMenuProps) {
  const location = useLocation();

  const handleNavigation = (path: string) => {
    onNavigate(path);
    onClose();
  };

  const isActive = (path: string) => {
    if (path === "/") {
      return location.pathname === "/";
    }
    return location.pathname.startsWith(path);
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Overlay */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="fixed inset-0 bg-black/50 z-40 md:hidden"
            onClick={onClose}
          />

          {/* Side Menu */}
          <motion.div
            initial={{ x: "-100%" }}
            animate={{ x: 0 }}
            exit={{ x: "-100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 200 }}
            className="fixed left-0 top-0 h-full w-80 max-w-[85vw] bg-white shadow-2xl z-50 md:hidden overflow-y-auto"
          >
            <div className="flex flex-col h-full">
              {/* Menu Header */}
              <div className="flex items-center justify-start p-4 border-b border-gray-200">
                <button
                  onClick={onClose}
                  className="p-3 rounded-full bg-gray-100 hover:bg-red-100 hover:scale-110 active:scale-95 transition-all duration-200 group shadow-sm hover:shadow-md"
                  aria-label="Close menu"
                >
                  <X className="w-7 h-7 text-gray-600 group-hover:text-red-600 transition-colors" />
                </button>
              </div>

              {/* Navigation Links */}
              <nav className="flex-1 py-6">
                <div className="space-y-1 px-4">
                  {navigationItems.map((item, i) => {
                    const active = isActive(item.path);
                    return (
                      <motion.button
                        key={i}
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.1 }}
                        onClick={() => handleNavigation(item.path)}
                        className={cn(
                          "w-full text-left px-4 py-3 rounded-lg font-medium transition-colors",
                          active
                            ? "bg-blue-600 text-white shadow-md"
                            : "text-gray-700 hover:bg-blue-50 hover:text-blue-600"
                        )}
                      >
                        {item.label}
                      </motion.button>
                    );
                  })}
                </div>
              </nav>

              {/* Action Buttons */}
              <div className="p-6 border-t border-gray-200 space-y-3">
                {actionButtons.map((button, i) => (
                  <Button
                    key={i}
                    onClick={() => handleNavigation(button.path)}
                    variant={
                      button.variant === "outline" ? "outline" : undefined
                    }
                    className={
                      button.variant === "outline"
                        ? "w-full text-blue-600 border-blue-600 hover:bg-blue-50"
                        : "w-full bg-blue-600 text-white hover:bg-blue-700 shadow-md shadow-blue-200"
                    }
                  >
                    {button.label}
                  </Button>
                ))}
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
