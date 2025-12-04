import React from "react";
import { motion } from "framer-motion";
import { Video } from "lucide-react";

export function Footer() {
  return (
    <motion.footer
      initial={{ opacity: 0 }}
      whileInView={{ opacity: 1 }}
      className="bg-gray-900 text-white py-12 sm:py-16"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-8 sm:gap-10 md:gap-12">
          <div className="sm:col-span-2 md:col-span-2">
            <div className="flex items-center gap-2 mb-4 sm:mb-6">
              <div className="bg-blue-600 p-2 rounded-lg">
                <Video className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
              </div>
              <span className="text-xl sm:text-2xl font-bold">AI-VIS</span>
            </div>
            <p className="text-sm sm:text-base text-gray-400 mb-6 sm:mb-8 max-w-md">
              Transforming the recruitment landscape with AI-powered video
              interviews that identify the best talent quickly and accurately.
            </p>
            <div className="flex gap-3 sm:gap-4">
              {["LinkedIn"].map((social) => (
                <a
                  key={social}
                  href="https://www.linkedin.com/in/muhammadjawadfareed/"
                  className="w-9 h-9 sm:w-10 sm:h-10 bg-gray-800 rounded-full flex items-center justify-center hover:bg-blue-600 transition-colors"
                >
                  <span className="text-xs">{social[0]}</span>
                </a>
              ))}
            </div>
          </div>
          <div className="sm:col-span-2 md:col-span-3 grid grid-cols-2 gap-6 sm:gap-8">
            {["Company", "Resources", "Support", "Legal"].map((section, i) => (
              <div key={i} className="space-y-3 sm:space-y-4">
                <h4 className="text-base sm:text-lg font-semibold text-gray-200">
                  {section}
                </h4>
                <ul className="space-y-2 text-gray-400">
                  {["About Us", "Careers", "Blog", "Contact Us"].map(
                    (item, j) => (
                      <li key={j}>
                        <a
                          href="#"
                          className="text-sm sm:text-base hover:text-white transition-colors"
                        >
                          {item}
                        </a>
                      </li>
                    )
                  )}
                </ul>
              </div>
            ))}
          </div>
        </div>
        <div className="border-t border-gray-700 mt-10 sm:mt-12 pt-6 sm:pt-8 text-center text-gray-500">
          <p className="text-xs sm:text-sm">
            &copy; 2024 AI-VIS. All rights reserved.
          </p>
          <p className="mt-2 text-xs sm:text-sm">
            Privacy Policy | Terms of Service
          </p>
        </div>
      </div>
    </motion.footer>
  );
}
