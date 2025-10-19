import React from "react";
import { motion } from "framer-motion";
import { Video, Clock, CheckCircle, Volume2, Loader2 } from "lucide-react";
import { Button } from "../ui/Button";
import { Progress } from "../ui/progress";

interface InterviewPopupModalProps {
  isVisible: boolean;
  isLoading: boolean;
  onStartInterview: () => void;
  totalQuestions?: number;
}

const popupVariants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.3, ease: "easeOut" },
  },
  exit: { opacity: 0, scale: 0.9, transition: { duration: 0.2 } },
};

export function InterviewPopupModal({
  isVisible,
  isLoading,
  onStartInterview,
  totalQuestions = 12,
}: InterviewPopupModalProps) {
  if (!isVisible) return null;

  return (
    <motion.div
      className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-3 sm:p-4 z-50"
      initial="hidden"
      animate="visible"
      exit="exit"
      variants={popupVariants}
    >
      <div className="bg-white rounded-xl sm:rounded-2xl shadow-2xl max-w-2xl w-full p-4 sm:p-6 lg:p-8 overflow-hidden">
        <motion.div
          className="text-center space-y-4 sm:space-y-6"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.5 }}
        >
          <div className="flex justify-center mb-3 sm:mb-4 lg:mb-6">
            <div className="p-2 sm:p-3 bg-indigo-100 rounded-full">
              <Video className="h-6 w-6 sm:h-8 sm:w-8 lg:h-10 lg:w-10 text-indigo-600" />
            </div>
          </div>

          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-gray-800 bg-clip-text text-transparent bg-gradient-to-r from-indigo-600 to-blue-600">
            Ready for Your Interview?
          </h1>

          <div className="space-y-3 sm:space-y-4 text-gray-600">
            <p className="text-sm sm:text-md lg:text-lg">
              This AI-powered interview will contain {totalQuestions} questions
              to assess your skills.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-4 lg:gap-8 my-3 sm:my-4 lg:my-6">
              <div className="flex flex-col items-center">
                <div className="p-1.5 sm:p-2 bg-blue-100 rounded-full mb-1 sm:mb-2">
                  <Clock className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-blue-600" />
                </div>
                <span className="text-xs sm:text-sm font-medium">
                  Approx. 20-30 min
                </span>
              </div>
              <div className="flex flex-col items-center">
                <div className="p-1.5 sm:p-2 bg-green-100 rounded-full mb-1 sm:mb-2">
                  <CheckCircle className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-green-600" />
                </div>
                <span className="text-xs sm:text-sm font-medium">
                  {totalQuestions} Questions
                </span>
              </div>
              <div className="flex flex-col items-center">
                <div className="p-1.5 sm:p-2 bg-amber-100 rounded-full mb-1 sm:mb-2">
                  <Volume2 className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-amber-600" />
                </div>
                <span className="text-xs sm:text-sm font-medium">
                  Voice Enabled
                </span>
              </div>
            </div>

            <div className="my-3 sm:my-4">
              <div className="mb-2 flex justify-between text-xs text-gray-500">
                <span>Question 1</span>
                <span className="text-xs sm:text-sm font-medium">
                  {totalQuestions} Questions +
                </span>
              </div>
              <Progress
                value={0}
                className="h-1.5 sm:h-2 rounded-full bg-gray-200"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 sm:gap-4 lg:gap-6 text-left text-xs sm:text-sm">
            <div className="p-3 sm:p-4 lg:p-5 bg-blue-50 rounded-lg sm:rounded-xl border border-blue-100 shadow-sm">
              <h3 className="font-semibold mb-2 sm:mb-3 text-blue-800 flex items-center">
                <span className="bg-blue-200 p-1 rounded-md mr-2 text-blue-700 text-sm sm:text-base">
                  ⚙️
                </span>
                Requirements
              </h3>
              <ul className="space-y-1 sm:space-y-1.5 lg:space-y-2 text-blue-700">
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-blue-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">
                    Stable internet connection
                  </span>
                </li>
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-blue-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">
                    Webcam & Microphone access
                  </span>
                </li>
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-blue-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">Quiet environment</span>
                </li>
              </ul>
            </div>

            <div className="p-3 sm:p-4 lg:p-5 bg-green-50 rounded-lg sm:rounded-xl border border-green-100 shadow-sm">
              <h3 className="font-semibold mb-2 sm:mb-3 text-green-800 flex items-center">
                <span className="bg-green-200 p-1 rounded-md mr-2 text-green-700 text-sm sm:text-base">
                  💡
                </span>
                Tips for Success
              </h3>
              <ul className="space-y-1 sm:space-y-1.5 lg:space-y-2 text-green-700">
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-green-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">
                    Speak clearly and confidently
                  </span>
                </li>
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-green-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">
                    Look directly at the camera
                  </span>
                </li>
                <li className="flex items-center">
                  <div className="h-1 w-1 sm:h-1.5 sm:w-1.5 rounded-full bg-green-500 mr-2 flex-shrink-0"></div>
                  <span className="text-xs sm:text-sm">
                    Use voice recording for answers
                  </span>
                </li>
              </ul>
            </div>
          </div>

          <Button
            size="lg"
            onClick={onStartInterview}
            disabled={isLoading}
            className="w-full mt-3 sm:mt-4 lg:mt-6 py-2.5 sm:py-3 lg:py-4 text-base sm:text-lg lg:text-xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 text-white shadow-xl rounded-full transition-all duration-300"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 animate-spin mr-2" />
            ) : (
              <Video className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 mr-2" />
            )}
            Start Interview
          </Button>

          <p className="text-xs text-gray-500 mt-2 sm:mt-3 lg:mt-4">
            By continuing, you agree to our terms for automated interviews.
          </p>
        </motion.div>
      </div>
    </motion.div>
  );
}
