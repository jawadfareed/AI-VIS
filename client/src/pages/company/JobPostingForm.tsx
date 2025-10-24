import { useState } from "react";
import { useForm } from "react-hook-form";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import {
  Briefcase,
  ArrowLeft,
  Building2,
  MapPin,
  Clock,
  DollarSign,
  FileText,
  ListChecks,
  Gift,
  Save,
  Send,
  Loader2,
  Plus,
  Trash2,
  HelpCircle,
} from "lucide-react";

import { DashboardLayout } from "../../components/layout/DashboardLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { toast } from "react-hot-toast";
import api from "../../api";
import { useAuthStore } from "../../store/authStore";

// Animation variants
const fadeInUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

const sectionVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
};

interface JobPostingForm {
  title: string;
  department: string;
  location: string;
  employment_type: string;
  experience_level: string;
  salary: string;
  description: string;
  requirements: string;
  benefits: string;
}

interface CustomQuestion {
  id: string;
  question: string;
  difficulty: string;
}

const experienceOptions = [
  { label: "Entry Level", value: "entry" },
  { label: "Mid Level", value: "mid" },
  { label: "Senior Level", value: "senior" },
  { label: "Lead", value: "lead" },
  { label: "Director", value: "director" },
];

const employmentTypes = [
  "Full-time",
  "Part-time",
  "Contract",
  "Internship",
  "Temporary",
];

export function JobPostingForm() {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDraft, setIsDraft] = useState(false);
  const [customQuestions, setCustomQuestions] = useState<CustomQuestion[]>([]);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
    watch,
  } = useForm<JobPostingForm>({
    defaultValues: {
      title: "",
      department: "",
      location: "",
      employment_type: "",
      experience_level: "",
      salary: "",
      description: "",
      requirements: "",
      benefits: "",
    },
  });

  const formValues = watch();
  const formCompletion = Object.entries(formValues).filter(
    ([, value]) => value && typeof value === "string" && value.trim() !== ""
  ).length;

  const formCompletionPercentage = Math.min(
    100,
    Math.round((formCompletion / 9) * 100)
  );

  // Add a new custom question
  const addCustomQuestion = () => {
    const newQuestion: CustomQuestion = {
      id: `q_${Date.now()}`,
      question: "",
      difficulty: "medium",
    };
    setCustomQuestions([...customQuestions, newQuestion]);
  };

  // Remove a custom question
  const removeCustomQuestion = (id: string) => {
    setCustomQuestions(customQuestions.filter((q) => q.id !== id));
  };

  // Update a custom question
  const updateCustomQuestion = (
    id: string,
    field: "question" | "difficulty",
    value: string
  ) => {
    setCustomQuestions(
      customQuestions.map((q) => (q.id === id ? { ...q, [field]: value } : q))
    );
  };

  const onSubmit = async (data: JobPostingForm) => {
    try {
      setIsSubmitting(true);

      // Filter out empty questions
      const validQuestions = customQuestions.filter(
        (q) => q.question.trim() !== ""
      );

      const response = await api.post("/jobs/", {
        ...data,
        employment_type: data.employment_type.toLowerCase().replace(" ", "-"),
        status: isDraft ? "draft" : "published",
        custom_questions:
          validQuestions.length > 0 ? validQuestions : undefined,
      });

      if (response.status === 201) {
        toast.success(
          isDraft ? "Job saved as draft!" : "Job posted successfully!",
          {
            position: "bottom-right",
            duration: 2000,
          }
        );
        reset();
        setCustomQuestions([]);
        setTimeout(() => {
          navigate(`/jobs/company/${user?.id}`);
        }, 500);
      }
    } catch (error: any) {
      console.error(error);
      if (error.response && error.response.status !== 401) {
        toast.error(isDraft ? "Failed to save draft" : "Failed to post job");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const saveDraft = () => {
    setIsDraft(true);
    handleSubmit(onSubmit)();
  };

  return (
    <DashboardLayout>
      {/* Header */}
      <motion.header
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ type: "spring", stiffness: 120, damping: 20 }}
        className="sticky top-0 bg-white/95 backdrop-blur-md py-3 sm:py-4 z-10 border-b border-gray-100 shadow-sm"
      >
        <div className="px-4 sm:px-6 max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center min-w-0 flex-1">
            <h1 className="text-lg sm:text-xl font-bold text-gray-900 truncate">
              Post New Job
            </h1>
          </div>
          <div className="flex items-center gap-2 sm:gap-3 flex-shrink-0">
            <Button
              variant="outline"
              className="text-gray-500 border-gray-200 hover:bg-gray-50 text-sm sm:text-base px-3 sm:px-4 py-2"
              onClick={() => navigate(`/jobs/company/${user?.id}`)}
            >
              <ArrowLeft className="w-3 h-3 sm:w-4 sm:h-4 mr-1 sm:mr-2" />
              <span className="hidden sm:inline">All Job Postings</span>
              <span className="sm:hidden">Back</span>
            </Button>
          </div>
        </div>
      </motion.header>

      <main className="py-4 sm:py-6 px-4 sm:px-6 bg-gradient-to-b from-blue-50 to-white">
        <div className="max-w-7xl mx-auto">
          {/* Banner */}
          <motion.div
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
            className="mb-6 sm:mb-8"
          >
            <div className="bg-gradient-to-r from-blue-600 to-blue-800 rounded-2xl shadow-lg overflow-hidden">
              <div className="px-4 sm:px-6 lg:px-8 py-6 sm:py-8 flex flex-col sm:flex-row sm:items-center sm:justify-between">
                <div className="mb-4 sm:mb-0 text-center sm:text-left">
                  <h2 className="text-xl sm:text-2xl lg:text-3xl font-bold text-white">
                    Create a New Job Opportunity
                  </h2>
                  <p className="text-blue-100 mt-2 text-sm sm:text-base max-w-xl">
                    Fill in the details to attract the best talent for your
                    team. Complete job postings receive 2x more qualified
                    applicants.
                  </p>
                </div>
                <div className="flex flex-col items-center mt-4 sm:mt-0">
                  <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-full bg-white/10 border-4 border-white/30 flex items-center justify-center text-white text-lg sm:text-2xl font-bold">
                    {formCompletionPercentage}%
                  </div>
                  <span className="text-blue-100 mt-2 text-xs sm:text-sm">
                    Form completion
                  </span>
                </div>
              </div>
            </div>
          </motion.div>

          <form
            onSubmit={handleSubmit((data) => {
              setIsDraft(false);
              onSubmit(data);
            })}
          >
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8">
              {/* Main Form Content */}
              <motion.div
                variants={sectionVariants}
                initial="hidden"
                whileInView="visible"
                className="lg:col-span-2"
              >
                <Card className="border border-gray-100 shadow-sm overflow-hidden">
                  <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex items-center">
                    <Briefcase className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                    <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                      Basic Information
                    </h3>
                  </div>
                  <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Job Title *
                        </label>
                        <input
                          {...register("title", {
                            required: "Title is required",
                          })}
                          className={`block w-full rounded-lg border p-2.5 sm:p-3 focus:ring-2 text-sm sm:text-base ${
                            errors.title
                              ? "border-red-500 focus:ring-red-200"
                              : "border-gray-300 focus:border-blue-500 focus:ring-blue-200"
                          }`}
                          placeholder="e.g., Senior Frontend Developer"
                        />
                        {errors.title && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.title.message}
                          </p>
                        )}
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Department *
                        </label>
                        <input
                          {...register("department", {
                            required: "Department is required",
                          })}
                          className={`block w-full rounded-lg border p-2.5 sm:p-3 focus:ring-2 text-sm sm:text-base ${
                            errors.department
                              ? "border-red-500 focus:ring-red-200"
                              : "border-gray-300 focus:border-blue-500 focus:ring-blue-200"
                          }`}
                          placeholder="e.g., Engineering"
                        />
                        {errors.department && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.department.message}
                          </p>
                        )}
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Location *
                        </label>
                        <input
                          {...register("location", {
                            required: "Location is required",
                          })}
                          className={`block w-full rounded-lg border p-2.5 sm:p-3 focus:ring-2 text-sm sm:text-base ${
                            errors.location
                              ? "border-red-500 focus:ring-red-200"
                              : "border-gray-300 focus:border-blue-500 focus:ring-blue-200"
                          }`}
                          placeholder="e.g., New York, NY or Remote"
                        />
                        {errors.location && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.location.message}
                          </p>
                        )}
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Employment Type *
                        </label>
                        <div className="relative">
                          <select
                            {...register("employment_type", {
                              required: "Employment type is required",
                            })}
                            aria-label="Employment Type"
                            className={`block w-full rounded-lg border p-2.5 sm:p-3 pr-10 focus:ring-2 text-sm sm:text-base appearance-none bg-white cursor-pointer transition-all duration-200 ${
                              errors.employment_type
                                ? "border-red-500 focus:ring-red-200 focus:border-red-500"
                                : "border-gray-300 focus:border-blue-500 focus:ring-blue-200 hover:border-gray-400"
                            }`}
                          >
                            <option value="" className="text-gray-400">
                              Select employment type
                            </option>
                            {employmentTypes.map((type) => (
                              <option
                                key={type}
                                value={type.toLowerCase()}
                                className="text-gray-900"
                              >
                                {type}
                              </option>
                            ))}
                          </select>
                          <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-gray-500">
                            <svg
                              className="h-4 w-4 sm:h-5 sm:w-5"
                              fill="none"
                              stroke="currentColor"
                              viewBox="0 0 24 24"
                            >
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M19 9l-7 7-7-7"
                              />
                            </svg>
                          </div>
                        </div>
                        {errors.employment_type && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.employment_type.message}
                          </p>
                        )}
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Experience Level *
                        </label>
                        <div className="relative">
                          <select
                            {...register("experience_level", {
                              required: "Experience level is required",
                            })}
                            aria-label="Experience Level"
                            className={`block w-full rounded-lg border p-2.5 sm:p-3 pr-10 focus:ring-2 text-sm sm:text-base appearance-none bg-white cursor-pointer transition-all duration-200 ${
                              errors.experience_level
                                ? "border-red-500 focus:ring-red-200 focus:border-red-500"
                                : "border-gray-300 focus:border-blue-500 focus:ring-blue-200 hover:border-gray-400"
                            }`}
                          >
                            <option value="" className="text-gray-400">
                              Select experience level
                            </option>
                            {experienceOptions.map((option) => (
                              <option
                                key={option.value}
                                value={option.value}
                                className="text-gray-900"
                              >
                                {option.label}
                              </option>
                            ))}
                          </select>
                          <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-gray-500">
                            <svg
                              className="h-4 w-4 sm:h-5 sm:w-5"
                              fill="none"
                              stroke="currentColor"
                              viewBox="0 0 24 24"
                            >
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M19 9l-7 7-7-7"
                              />
                            </svg>
                          </div>
                        </div>
                        {errors.experience_level && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.experience_level.message}
                          </p>
                        )}
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Salary Range
                        </label>
                        <input
                          {...register("salary")}
                          className="block w-full rounded-lg border p-2.5 sm:p-3 border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200 text-sm sm:text-base"
                          placeholder="e.g., $80,000 - $120,000"
                        />
                      </div>
                    </div>
                  </div>
                </Card>

                {/* Job Description Section */}
                <motion.div
                  variants={fadeInUp}
                  transition={{ delay: 0.1 }}
                  className="mt-8"
                >
                  <Card className="border border-gray-100 shadow-sm overflow-hidden">
                    <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex items-center">
                      <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                      <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                        Job Description
                      </h3>
                    </div>
                    <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Job Description *
                        </label>
                        <textarea
                          {...register("description", {
                            required: "Description is required",
                            minLength: {
                              value: 30,
                              message:
                                "Description must be at least 30 characters",
                            },
                          })}
                          rows={4}
                          className={`mt-1 block w-full rounded-lg border p-2.5 sm:p-3 focus:ring-2 text-sm sm:text-base ${
                            errors.description
                              ? "border-red-500 focus:ring-red-200"
                              : "border-gray-300 focus:border-blue-500 focus:ring-blue-200"
                          }`}
                          placeholder="Describe the role, responsibilities, and what success looks like in this position..."
                        />
                        {errors.description && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.description.message}
                          </p>
                        )}
                        <p className="text-xs text-gray-500 italic">
                          Pro tip: Be specific about day-to-day responsibilities
                          to attract the right candidates
                        </p>
                      </div>
                    </div>
                  </Card>
                </motion.div>

                {/* Requirements & Benefits Section */}
                <motion.div
                  variants={fadeInUp}
                  transition={{ delay: 0.2 }}
                  className="mt-8"
                >
                  <Card className="border border-gray-100 shadow-sm overflow-hidden">
                    <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex items-center">
                      <ListChecks className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                      <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                        Requirements & Benefits
                      </h3>
                    </div>
                    <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                          Requirements *
                        </label>
                        <textarea
                          {...register("requirements", {
                            required: "Requirements are required",
                            minLength: {
                              value: 50,
                              message:
                                "Requirements must be at least 50 characters",
                            },
                          })}
                          rows={4}
                          className={`mt-1 block w-full rounded-lg border p-2.5 sm:p-3 focus:ring-2 text-sm sm:text-base ${
                            errors.requirements
                              ? "border-red-500 focus:ring-red-200"
                              : "border-gray-300 focus:border-blue-500 focus:ring-blue-200"
                          }`}
                          placeholder="List the required skills, qualifications, and experience..."
                        />
                        {errors.requirements && (
                          <p className="mt-1 text-xs sm:text-sm text-red-600">
                            {errors.requirements.message}
                          </p>
                        )}
                        <p className="text-xs text-gray-500 italic">
                          Pro tip: Separate must-have skills from nice-to-have
                          skills to expand your candidate pool
                        </p>
                      </div>

                      <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700 flex items-center">
                          <Gift className="w-4 h-4 mr-1 text-gray-500" />
                          Benefits
                        </label>
                        <textarea
                          {...register("benefits")}
                          rows={3}
                          className="mt-1 block w-full rounded-lg border p-2.5 sm:p-3 border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200 text-sm sm:text-base"
                          placeholder="Describe the benefits package, perks, and company culture..."
                        />
                        <p className="text-xs text-gray-500 italic">
                          Pro tip: Highlighting unique benefits can help your
                          job stand out from competitors
                        </p>
                      </div>
                    </div>
                  </Card>
                </motion.div>

                {/* Custom Interview Questions Section */}
                <motion.div
                  variants={fadeInUp}
                  transition={{ delay: 0.3 }}
                  className="mt-8"
                >
                  <Card className="border border-gray-100 shadow-sm overflow-hidden">
                    <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex items-center justify-between">
                      <div className="flex items-center">
                        <HelpCircle className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                        <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                          Custom Interview Questions
                        </h3>
                        <span className="ml-2 text-xs text-gray-500">
                          (Optional)
                        </span>
                      </div>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={addCustomQuestion}
                        className="flex items-center gap-1 text-xs sm:text-sm"
                      >
                        <Plus className="w-3 h-3 sm:w-4 sm:h-4" />
                        Add Question
                      </Button>
                    </div>
                    <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
                      <div className="space-y-2">
                        <p className="text-sm text-gray-600">
                          Add custom questions that will be asked during the AI
                          interview along with auto-generated questions. These
                          questions help you assess specific skills or knowledge
                          relevant to the role.
                        </p>
                        <p className="text-xs text-gray-500 italic">
                          Pro tip: Add questions about your tech stack, team
                          culture, or specific project challenges
                        </p>
                      </div>

                      {customQuestions.length === 0 ? (
                        <div className="text-center py-8 border-2 border-dashed border-gray-200 rounded-lg">
                          <HelpCircle className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                          <p className="text-sm text-gray-500 mb-4">
                            No custom questions added yet
                          </p>
                          <Button
                            type="button"
                            variant="outline"
                            onClick={addCustomQuestion}
                            className="mx-auto"
                          >
                            <Plus className="w-4 h-4 mr-2" />
                            Add Your First Question
                          </Button>
                        </div>
                      ) : (
                        <div className="space-y-4">
                          {customQuestions.map((question, index) => (
                            <motion.div
                              key={question.id}
                              initial={{ opacity: 0, y: -10 }}
                              animate={{ opacity: 1, y: 0 }}
                              exit={{ opacity: 0, y: -10 }}
                              className="border border-gray-200 rounded-lg p-4 bg-gray-50 hover:bg-gray-100 transition-colors"
                            >
                              <div className="flex items-start justify-between mb-3">
                                <span className="text-sm font-medium text-gray-700">
                                  Question {index + 1}
                                </span>
                                <button
                                  type="button"
                                  onClick={() =>
                                    removeCustomQuestion(question.id)
                                  }
                                  className="text-red-500 hover:text-red-700 transition-colors"
                                >
                                  <Trash2 className="w-4 h-4" />
                                </button>
                              </div>
                              <div className="space-y-3">
                                <div>
                                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
                                    Question Text *
                                  </label>
                                  <textarea
                                    value={question.question}
                                    onChange={(e) =>
                                      updateCustomQuestion(
                                        question.id,
                                        "question",
                                        e.target.value
                                      )
                                    }
                                    rows={3}
                                    className="block w-full rounded-lg border border-gray-300 p-2.5 focus:ring-2 focus:ring-blue-200 focus:border-blue-500 text-sm"
                                    placeholder="e.g., What experience do you have with React and TypeScript?"
                                  />
                                </div>
                                <div>
                                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
                                    Difficulty Level
                                  </label>
                                  <div className="relative">
                                    <select
                                      value={question.difficulty}
                                      onChange={(e) =>
                                        updateCustomQuestion(
                                          question.id,
                                          "difficulty",
                                          e.target.value
                                        )
                                      }
                                      aria-label="Question Difficulty Level"
                                      className="block w-full rounded-lg border border-gray-300 p-2.5 pr-10 focus:ring-2 focus:ring-blue-200 focus:border-blue-500 text-sm appearance-none bg-white cursor-pointer transition-all duration-200 hover:border-gray-400"
                                    >
                                      <option
                                        value="easy"
                                        className="text-gray-900"
                                      >
                                        🟢 Easy
                                      </option>
                                      <option
                                        value="medium"
                                        className="text-gray-900"
                                      >
                                        🟡 Medium
                                      </option>
                                      <option
                                        value="hard"
                                        className="text-gray-900"
                                      >
                                        🔴 Hard
                                      </option>
                                    </select>
                                    <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-gray-500">
                                      <svg
                                        className="h-4 w-4"
                                        fill="none"
                                        stroke="currentColor"
                                        viewBox="0 0 24 24"
                                      >
                                        <path
                                          strokeLinecap="round"
                                          strokeLinejoin="round"
                                          strokeWidth={2}
                                          d="M19 9l-7 7-7-7"
                                        />
                                      </svg>
                                    </div>
                                  </div>
                                </div>
                              </div>
                            </motion.div>
                          ))}
                        </div>
                      )}

                      {customQuestions.length > 0 && (
                        <div className="flex items-center justify-between pt-4 border-t border-gray-200">
                          <p className="text-sm text-gray-600">
                            <span className="font-semibold">
                              {customQuestions.length}
                            </span>{" "}
                            custom{" "}
                            {customQuestions.length === 1
                              ? "question"
                              : "questions"}{" "}
                            added
                          </p>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={addCustomQuestion}
                            className="flex items-center gap-1"
                          >
                            <Plus className="w-4 h-4" />
                            Add Another
                          </Button>
                        </div>
                      )}
                    </div>
                  </Card>
                </motion.div>
              </motion.div>

              {/* Right Sidebar */}
              <motion.div
                variants={sectionVariants}
                initial="hidden"
                whileInView="visible"
                transition={{ delay: 0.2 }}
                className="space-y-8"
              >
                {/* Job Preview */}
                <Card className="border border-gray-100 shadow-sm overflow-hidden lg:sticky lg:top-24">
                  <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex justify-between items-center">
                    <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                      Job Preview
                    </h3>
                  </div>
                  <div className="p-3 sm:p-4 space-y-3 sm:space-y-4">
                    {formValues.title ? (
                      <h4 className="font-bold text-sm sm:text-lg text-gray-900">
                        {formValues.title}
                      </h4>
                    ) : (
                      <div className="h-5 sm:h-6 bg-gray-100 rounded animate-pulse"></div>
                    )}

                    <div className="flex flex-wrap gap-1 sm:gap-2">
                      {formValues.department && (
                        <span className="inline-flex items-center px-2 sm:px-2.5 py-0.5 rounded-md text-xs font-medium bg-blue-100 text-blue-800">
                          <Building2 className="w-3 h-3 mr-1" />
                          <span className="truncate">
                            {formValues.department}
                          </span>
                        </span>
                      )}

                      {formValues.location && (
                        <span className="inline-flex items-center px-2 sm:px-2.5 py-0.5 rounded-md text-xs font-medium bg-green-100 text-green-800">
                          <MapPin className="w-3 h-3 mr-1" />
                          <span className="truncate">
                            {formValues.location}
                          </span>
                        </span>
                      )}

                      {formValues.employment_type && (
                        <span className="inline-flex items-center px-2 sm:px-2.5 py-0.5 rounded-md text-xs font-medium bg-purple-100 text-purple-800">
                          <Clock className="w-3 h-3 mr-1" />
                          <span className="truncate">
                            {formValues.employment_type}
                          </span>
                        </span>
                      )}
                    </div>

                    {formValues.description ? (
                      <p className="text-sm text-gray-600 line-clamp-3">
                        {formValues.description}
                      </p>
                    ) : (
                      <div className="space-y-2">
                        <div className="h-3 bg-gray-100 rounded animate-pulse"></div>
                        <div className="h-3 bg-gray-100 rounded animate-pulse"></div>
                        <div className="h-3 bg-gray-100 rounded animate-pulse w-3/4"></div>
                      </div>
                    )}

                    {formValues.salary && (
                      <div className="flex items-center text-sm text-gray-600">
                        <DollarSign className="w-4 h-4 mr-1 text-gray-400" />
                        {formValues.salary}
                      </div>
                    )}

                    {customQuestions.length > 0 && (
                      <div className="flex items-center text-sm text-gray-600 mt-3 pt-3 border-t border-gray-200">
                        <HelpCircle className="w-4 h-4 mr-1 text-blue-500" />
                        <span className="font-medium">
                          {customQuestions.length}
                        </span>
                        <span className="ml-1">
                          custom{" "}
                          {customQuestions.length === 1
                            ? "question"
                            : "questions"}
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Form Progress */}
                  <div className="px-4 sm:px-6 py-3 sm:py-4 bg-gray-50 border-t border-gray-100">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">
                      Form Progress
                    </h4>
                    <div className="w-full bg-gray-200 rounded-full h-2 sm:h-2.5">
                      <div
                        className="bg-blue-600 h-2 sm:h-2.5 rounded-full transition-all duration-300"
                        // Dynamic width for progress bar - inline style is required
                        style={{ width: `${formCompletionPercentage}%` }}
                      ></div>
                    </div>
                    <p className="mt-2 text-xs text-gray-500">
                      {formCompletionPercentage === 100
                        ? "All set! Ready to post your job."
                        : "Complete all fields for best results."}
                    </p>
                  </div>

                  {/* Submit Buttons */}
                  <div className="p-3 sm:p-4 bg-white border-t border-gray-100 space-y-2 sm:space-y-3">
                    <Button
                      type="submit"
                      className="w-full bg-blue-600 hover:bg-blue-700 flex items-center justify-center text-sm sm:text-base py-2.5 sm:py-3"
                      disabled={isSubmitting}
                    >
                      {isSubmitting && !isDraft ? (
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      ) : (
                        <Send className="w-4 h-4 mr-2" />
                      )}
                      Post Job Now
                    </Button>

                    <Button
                      type="button"
                      variant="outline"
                      className="w-full border-gray-300 text-gray-700 hover:bg-gray-50 flex items-center justify-center text-sm sm:text-base py-2.5 sm:py-3"
                      onClick={saveDraft}
                      disabled={isSubmitting}
                    >
                      {isSubmitting && isDraft ? (
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      ) : (
                        <Save className="w-4 h-4 mr-2" />
                      )}
                      Save as Draft
                    </Button>
                  </div>
                </Card>
              </motion.div>
            </div>
          </form>
        </div>
      </main>
    </DashboardLayout>
  );
}
