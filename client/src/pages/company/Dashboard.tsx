// src/pages/company/CompanyDashboard.tsx
import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  Users,
  Briefcase,
  MessageSquare,
  TrendingUp,
  Search,
  Bell,
  ChevronDown,
  Filter,
  Calendar,
  Download,
  Plus,
  MoreHorizontal,
  Video,
  Building2,
  PieChart,
  FileText,
  ArrowRight,
  Clock,
  CheckCircle2,
  XCircle,
  BarChart,
} from "lucide-react";
import { DashboardLayout } from "../../components/layout/DashboardLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { useNavigate, useParams } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";
import { Job } from "../../types";
import api from "../../api";
import toast from "react-hot-toast";

// Animation variants
const fadeInUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

const sectionVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
};

interface RecentApplication {
  id: string;
  user_name: string;
  position: string;
  status: string;
  created_at: string;
  match_score: string;
  skills: string[];
  job_details: {
    title: string;
  };
}

export function CompanyDashboard() {
  const [recentApplications, setRecentApplications] = useState<
    RecentApplication[]
  >([]);
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const { companyId } = useParams();
  const [isLoading, setIsLoading] = useState(true);
  const [loading, setLoading] = useState(true);
  const [companyName, setCompanyName] = useState("");
  const [applicationCount, setApplicationCount] = useState(0);
  const [interviewCount, setInterviewCount] = useState(0);
  const [jobs, setJobs] = useState<Job[]>([]);

  useEffect(() => {
    const fetchRecentApplications = async () => {
      try {
        const res = await api.get(`/applications/company/${user?.id}`);
        const apps = res.data.results || res.data;

        const formatted = apps
          .sort(
            (a: any, b: any) =>
              new Date(b.created_at).getTime() -
              new Date(a.created_at).getTime()
          )
          .slice(0, 3)
          .map((a: any) => ({
            id: a.id,
            user_name: a.user_name || "Candidate",
            position: a.job_details?.title || "N/A",
            status: a.status || "Pending Review",
            created_at: new Date(a.created_at).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            }),
            match_score: `${a.match_score}%`,
            skills: Array.isArray(a.missing_skills)
              ? a.missing_skills
              : (a.missing_skills || "")
                  .split(",")
                  .map((s: string) => s.trim())
                  .filter(Boolean),
            job_details: a.job_details,
          }));

        setRecentApplications(formatted);
      } catch (error) {
        console.error("Failed to fetch recent applications", error);
        toast.error("Unable to load recent applications");
      }
    };

    if (user?.id) fetchRecentApplications();
  }, [user?.id]);

  useEffect(() => {
    const fetchScheduledInterviews = async () => {
      try {
        const res = await api.get(
          `/applications/company/${user?.id}/interviews/scheduled/`
        );
        setInterviewCount(res.data.count);
      } catch (error) {
        console.error("Error fetching scheduled interviews:", error);
      }
    };

    if (user?.id) {
      fetchScheduledInterviews();
    }
  }, [user?.id]);

  useEffect(() => {
    const fetchApplications = async () => {
      try {
        const res = await api.get(`/applications/company/${user?.id}`);
        const apps = res.data.results || res.data;
        setApplicationCount(apps.length);
      } catch (error) {
        console.error("Error fetching applications by company:", error);
      }
    };

    if (user?.id) {
      fetchApplications();
    }
  }, [user?.id]);

  useEffect(() => {
    const fetchCompanyJobs = async () => {
      try {
        const response = await api.get(`/jobs/company/${user?.id}`);
        const responseData = response.data.results || response.data;
        setJobs(responseData);
        if (responseData.length > 0) {
          setCompanyName(responseData[0].company_name);
        }
      } catch (error) {
        console.error("Error fetching company jobs:", error);
        toast.error("Failed to load job postings");
      } finally {
        setLoading(false);
      }
    };

    if (user?.id) fetchCompanyJobs();
  }, [companyId, user?.id]);

  // Simulate loading state
  useEffect(() => {
    const timer = setTimeout(() => {
      setIsLoading(false);
    }, 800);
    return () => clearTimeout(timer);
  }, []);

  // Sample data
  const stats = [
    {
      label: "Total Applications",
      value: applicationCount.toString(),
      icon: Users,
      change: "+4%",
      color: "bg-blue-600",
      trend: "up",
    },
    {
      label: "Active Jobs",
      value: jobs.length.toString(),
      icon: Briefcase,
      change: "+5%",
      color: "bg-green-500",
      trend: "up",
    },
    {
      label: "Interviews Scheduled",
      value: interviewCount.toString(),
      icon: MessageSquare,
      change: "+2",
      color: "bg-purple-500",
      trend: "up",
    },
    {
      label: "Hiring Rate",
      value: "6%",
      icon: TrendingUp,
      change: "+3%",
      color: "bg-yellow-500",
      trend: "up",
    },
  ];

  // const activeJobs = [
  //   {
  //     id: "1",
  //     title: "Senior Frontend Developer",
  //     applications: 45,
  //     deadline: "May 20, 2025",
  //     department: "Engineering",
  //     location: "Remote",
  //     posted: "May 1, 2025",
  //   },
  //   {
  //     id: "2",
  //     title: "UX Designer",
  //     applications: 32,
  //     deadline: "May 25, 2025",
  //     department: "Design",
  //     location: "New York, NY",
  //     posted: "May 3, 2025",
  //   },
  // ];

  // const todayInterviews = [
  //   {
  //     id: "1",
  //     name: "Jane Smith",
  //     position: "UX Designer",
  //     time: "10:30 AM - 11:15 AM",
  //     type: "Video Call",
  //     status: "Upcoming",
  //   },
  //   {
  //     id: "2",
  //     name: "Mike Johnson",
  //     position: "Backend Developer",
  //     time: "2:00 PM - 2:45 PM",
  //     type: "In-Person",
  //     status: "Upcoming",
  //   },
  // ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Pending Review":
        return "bg-yellow-100 text-yellow-800";
      case "Interview Scheduled":
        return "bg-blue-100 text-blue-800";
      case "Under Consideration":
        return "bg-purple-100 text-purple-800";
      case "Offer Sent":
        return "bg-green-100 text-green-800";
      case "Technical Assessment":
        return "bg-orange-100 text-orange-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  // const renderInterviewIcon = (type: string) => {
  //   if (type === "Video Call") {
  //     return <Video className="w-5 h-5 text-blue-500" />;
  //   }
  //   return <Users className="w-5 h-5 text-green-500" />;
  // };

  // const renderInterviewStatus = (status: string) => {
  //   if (status === "Completed") {
  //     return <CheckCircle2 className="w-4 h-4 text-green-500" />;
  //   }
  //   return <Clock className="w-4 h-4 text-blue-500" />;
  // };

  if (isLoading) {
    return (
      <DashboardLayout>
        <div className="h-screen w-full flex justify-center items-center">
          <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
        </div>
      </DashboardLayout>
    );
  }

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
              Dashboard
            </h1>
          </div>
          <div className="flex items-center gap-2 sm:gap-3 flex-shrink-0">
            <div className="relative hidden lg:block">
              <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Search..."
                className="pl-10 pr-4 py-2 rounded-lg border border-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm w-48 xl:w-64"
              />
            </div>

            <button className="p-1.5 sm:p-2 rounded-full hover:bg-gray-100 relative">
              <Bell className="w-4 h-4 sm:w-5 sm:h-5 text-gray-600" />
              <span className="absolute top-0.5 right-0.5 w-1.5 h-1.5 sm:w-2 sm:h-2 bg-red-500 rounded-full"></span>
            </button>

            <div className="flex items-center gap-1 sm:gap-2 cursor-pointer">
              <div className="w-7 h-7 sm:w-8 sm:h-8 bg-blue-600 rounded-full flex items-center justify-center text-white font-medium text-xs sm:text-sm">
                {user?.name?.charAt(0) || "C"}
              </div>
              <span className="text-xs sm:text-sm font-medium hidden sm:block truncate max-w-24">
                {user?.name || "Company"}
              </span>
              <ChevronDown className="w-3 h-3 sm:w-4 sm:h-4 text-gray-500 hidden sm:block" />
            </div>
          </div>
        </div>
      </motion.header>

      <main className="py-4 sm:py-6 px-4 sm:px-6 bg-gradient-to-b from-blue-50 to-white">
        <div className="max-w-7xl mx-auto">
          {/* Dashboard Welcome Banner */}
          <motion.div
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
            className="mb-6 sm:mb-8"
          >
            <div className="bg-gradient-to-r from-blue-600 to-blue-800 rounded-2xl shadow-lg overflow-hidden">
              <div className="px-4 sm:px-6 lg:px-8 py-6 sm:py-8 lg:py-10 flex flex-col sm:flex-row sm:items-center sm:justify-between">
                <div className="mb-4 sm:mb-0 text-center sm:text-left">
                  <h2 className="text-xl sm:text-2xl lg:text-3xl font-bold text-white">
                    Welcome back, {user?.name || "Company"}!
                  </h2>
                  <p className="text-blue-100 mt-2 text-sm sm:text-base max-w-xl">
                    Your dashboard reflects your company's momentum. Keep
                    leading with vision every decision here drives growth,
                    innovation, and success.
                  </p>
                </div>
                <div className="flex justify-center sm:justify-end mt-4 sm:mt-0">
                  <Button
                    className="bg-white text-blue-600 hover:bg-blue-50 text-sm sm:text-base px-4 sm:px-6 py-2 sm:py-3"
                    onClick={() => navigate(`/company/post-job/${user?.id}`)}
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    Post New Job
                  </Button>
                </div>
              </div>
            </div>
          </motion.div>

          {/* Stats Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 mb-6 sm:mb-8">
            {stats.map((stat, i) => (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
              >
                <Card className="overflow-hidden border border-gray-100 shadow-sm hover:shadow-md transition-shadow">
                  <div className="p-4 sm:p-6">
                    <div className="flex justify-between items-center">
                      <div className="min-w-0 flex-1">
                        <p className="text-xs sm:text-sm font-medium text-gray-500 truncate">
                          {stat.label}
                        </p>
                        <p className="text-xl sm:text-2xl font-bold text-gray-900 mt-1">
                          {stat.value}
                        </p>
                      </div>
                      <div
                        className={`${stat.color} p-2 sm:p-3 rounded-lg flex-shrink-0 ml-3`}
                      >
                        <stat.icon className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
                      </div>
                    </div>
                    <div className="mt-3 sm:mt-4 flex items-center text-xs sm:text-sm">
                      <span
                        className={`font-medium ${
                          stat.trend === "up"
                            ? "text-green-500"
                            : "text-red-500"
                        }`}
                      >
                        {stat.change}
                      </span>
                      <span className="text-gray-500 ml-2 truncate">
                        from last month
                      </span>
                    </div>
                  </div>
                </Card>
              </motion.div>
            ))}
          </div>

          {/* Main Content Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8">
            {/* Recent Applications */}
            <motion.div
              variants={sectionVariants}
              initial="hidden"
              whileInView="visible"
              className="lg:col-span-2"
            >
              <Card className="border border-gray-100 shadow-sm overflow-hidden">
                <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3">
                  <div className="flex items-center">
                    <Users className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                    <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                      Recent Applications
                    </h3>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-gray-500 hover:text-blue-600 text-xs sm:text-sm px-2 sm:px-3"
                    >
                      <Filter className="w-3 h-3 sm:w-4 sm:h-4 mr-1" />
                      Filter
                    </Button>
                  </div>
                </div>
                <div className="divide-y divide-gray-100">
                  {recentApplications.map((app) => (
                    <div
                      key={app.id}
                      className="p-3 sm:p-4 hover:bg-blue-50 transition-colors cursor-pointer"
                      onClick={() => navigate(`/company/${user?.id}/dashboard`)}
                    >
                      <div className="flex items-start">
                        <div className="w-8 h-8 sm:w-10 sm:h-10 bg-gradient-to-br from-blue-500 to-blue-600 text-white rounded-full flex items-center justify-center font-medium mr-3 sm:mr-4 shadow-sm flex-shrink-0 text-sm">
                          {app.user_name.charAt(0)}
                        </div>
                        <div className="flex-grow min-w-0">
                          <div className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-2">
                            <div className="min-w-0 flex-1">
                              <h4 className="font-medium text-gray-900 text-sm sm:text-base truncate">
                                {app.user_name}
                              </h4>
                              <p className="text-xs sm:text-sm text-gray-600 mt-1 truncate">
                                {app.position}
                              </p>
                            </div>
                            <div className="flex items-center gap-2 flex-shrink-0">
                              <span className="text-xs sm:text-sm text-gray-500">
                                {app.created_at}
                              </span>
                              <span
                                className={`inline-flex items-center px-2 sm:px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(
                                  app.status
                                )}`}
                              >
                                {app.status}
                              </span>
                            </div>
                          </div>
                          <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center mt-2 gap-2">
                            <div className="flex flex-wrap gap-1">
                              {app.skills.slice(0, 3).map((skill, index) => (
                                <span
                                  key={index}
                                  className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-700 truncate max-w-20"
                                >
                                  {skill}
                                </span>
                              ))}
                              {app.skills.length > 3 && (
                                <span className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-700">
                                  +{app.skills.length - 3}
                                </span>
                              )}
                            </div>
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800 flex-shrink-0">
                              {app.match_score} Match
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="px-4 sm:px-6 py-3 sm:py-4 bg-gray-50 flex justify-center">
                  <Button
                    variant="ghost"
                    className="text-blue-600 hover:text-blue-800 flex items-center text-sm sm:text-base"
                    onClick={() => navigate(`/company/${user?.id}/dashboard`)}
                  >
                    View All Applications
                    <ArrowRight className="w-3 h-3 sm:w-4 sm:h-4 ml-2" />
                  </Button>
                </div>
              </Card>

              {/* Additional Card - Analytics Overview */}
              {/* <motion.div
                variants={fadeInUp}
                transition={{ delay: 0.3 }}
                className="mt-8"
              >
                <Card className="border border-gray-100 shadow-sm overflow-hidden">
                  <div className="px-6 py-4 border-b border-gray-100 flex justify-between items-center">
                    <div className="flex items-center">
                      <BarChart className="w-5 h-5 text-blue-600 mr-2" />
                      <h3 className="text-lg font-semibold text-gray-900">
                        Recruitment Analytics
                      </h3>
                    </div>
                    <div className="flex gap-2">
                      <select
                        className="text-sm border border-gray-200 rounded-md px-2 py-1"
                        aria-label="Select time range"
                      >
                        <option>Last 30 days</option>
                        <option>Last 90 days</option>
                        <option>This year</option>
                      </select>
                    </div>
                  </div>
                  <div className="p-6">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                      <div className="flex flex-col">
                        <h4 className="text-sm font-medium text-gray-500 mb-2">
                          Time to Hire
                        </h4>
                        <div className="flex items-end">
                          <span className="text-2xl font-semibold text-gray-900">
                            18
                          </span>
                          <span className="text-gray-600 ml-1">days</span>
                        </div>
                        <span className="text-xs text-green-500 mt-1">
                          ↓ 2 days from last month
                        </span>
                      </div>
                      <div className="flex flex-col">
                        <h4 className="text-sm font-medium text-gray-500 mb-2">
                          Application Completion
                        </h4>
                        <div className="flex items-end">
                          <span className="text-2xl font-semibold text-gray-900">
                            82%
                          </span>
                        </div>
                        <span className="text-xs text-green-500 mt-1">
                          ↑ 5% from last month
                        </span>
                      </div>
                      <div className="flex flex-col">
                        <h4 className="text-sm font-medium text-gray-500 mb-2">
                          Interview Success
                        </h4>
                        <div className="flex items-end">
                          <span className="text-2xl font-semibold text-gray-900">
                            68%
                          </span>
                        </div>
                        <span className="text-xs text-green-500 mt-1">
                          ↑ 7% from last month
                        </span>
                      </div>
                    </div>
                    <div className="mt-6 pt-6 border-t border-gray-100">
                      <h4 className="text-sm font-medium text-gray-500 mb-3">
                        Application Sources
                      </h4>
                      <div className="space-y-3">
                        <div>
                          <div className="flex justify-between text-sm mb-1">
                            <span>Company Website</span>
                            <span className="font-medium">45%</span>
                          </div>
                          <div className="w-full bg-gray-200 rounded-full h-2">
                            <div
                              className="bg-blue-600 h-2 rounded-full"
                              style={{ width: "45%" }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="flex justify-between text-sm mb-1">
                            <span>LinkedIn</span>
                            <span className="font-medium">28%</span>
                          </div>
                          <div className="w-full bg-gray-200 rounded-full h-2">
                            <div
                              className="bg-blue-600 h-2 rounded-full"
                              style={{ width: "28%" }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="flex justify-between text-sm mb-1">
                            <span>Indeed</span>
                            <span className="font-medium">17%</span>
                          </div>
                          <div className="w-full bg-gray-200 rounded-full h-2">
                            <div
                              className="bg-blue-600 h-2 rounded-full"
                              style={{ width: "17%" }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="flex justify-between text-sm mb-1">
                            <span>Referrals</span>
                            <span className="font-medium">10%</span>
                          </div>
                          <div className="w-full bg-gray-200 rounded-full h-2">
                            <div
                              className="bg-blue-600 h-2 rounded-full"
                              style={{ width: "10%" }}
                            ></div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="px-6 py-3 bg-gray-50 flex justify-end">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-blue-600 hover:bg-blue-50"
                      onClick={() => navigate("/company/analytics")}
                    >
                      View Detailed Analytics
                    </Button>
                  </div>
                </Card>
              </motion.div> */}
            </motion.div>

            {/* Right Column */}
            <motion.div
              variants={sectionVariants}
              initial="hidden"
              whileInView="visible"
              transition={{ delay: 0.2 }}
              className="space-y-8"
            >
              {/* Active Jobs */}
              <Card className="border border-gray-100 shadow-sm overflow-hidden">
                <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3">
                  <div className="flex items-center">
                    <Briefcase className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600 mr-2" />
                    <h3 className="text-base sm:text-lg font-semibold text-gray-900">
                      Active Job Listings
                    </h3>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-blue-600 hover:bg-blue-50 text-xs sm:text-sm px-2 sm:px-3"
                    onClick={() => navigate(`/jobs/company/${user?.id}`)}
                  >
                    View All
                  </Button>
                </div>
                <div className="divide-y divide-gray-100">
                  {jobs.slice(0, 2).map((job) => (
                    <div
                      key={job.id}
                      className="p-3 sm:p-4 hover:bg-blue-50 transition-colors cursor-pointer"
                      onClick={() => navigate(`/jobs/company/${user?.id}`)}
                    >
                      <div className="flex justify-between mb-2">
                        <h4 className="font-medium text-gray-900 text-sm sm:text-base truncate flex-1">
                          {job.title}
                        </h4>
                        <button className="text-gray-400 hover:text-gray-600 flex-shrink-0 ml-2">
                          <MoreHorizontal className="w-3 h-3 sm:w-4 sm:h-4" />
                        </button>
                      </div>
                      <div className="flex flex-col sm:flex-row sm:justify-between gap-2 text-xs sm:text-sm">
                        <div className="flex items-center text-gray-600">
                          <Building2 className="w-3 h-3 sm:w-4 sm:h-4 mr-1 flex-shrink-0" />
                          <span className="truncate">
                            {job.department || "Department"}
                          </span>
                        </div>
                        <span className="inline-flex items-center text-blue-600">
                          <Users className="w-3 h-3 sm:w-4 sm:h-4 mr-1" />
                          {job.application_count || 0} applicants
                        </span>
                      </div>
                      <div className="flex justify-between mt-2 sm:mt-3">
                        <div className="flex text-xs text-gray-500 items-center">
                          <Calendar className="w-3 h-3 mr-1" />
                          <span>
                            Posted:{" "}
                            {new Date(job.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="px-4 sm:px-6 py-3 sm:py-4 bg-gray-50 text-center">
                  <Button
                    variant="ghost"
                    className="text-blue-600 hover:text-blue-800 flex items-center justify-center text-sm sm:text-base"
                    onClick={() => navigate(`/company/post-job/${user?.id}`)}
                  >
                    <Plus className="w-3 h-3 sm:w-4 sm:h-4 mr-1" />
                    Post New Job
                  </Button>
                </div>
              </Card>

              {/* Upcoming Interviews Card */}
              {/* <Card className="border border-gray-100 shadow-sm overflow-hidden">
                <div className="px-6 py-4 border-b border-gray-100 flex justify-between items-center">
                  <div className="flex items-center">
                    <MessageSquare className="w-5 h-5 text-blue-600 mr-2" />
                    <h3 className="text-lg font-semibold text-gray-900">
                      Today's Interviews
                    </h3>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-blue-600 hover:bg-blue-50"
                    onClick={() => navigate("/company/interviews")}
                  >
                    Calendar
                  </Button>
                </div>
                <div className="divide-y divide-gray-100">
                  {todayInterviews.map((interview) => (
                    <div
                      key={interview.id}
                      className="p-4 hover:bg-blue-50 transition-colors cursor-pointer"
                      onClick={() =>
                        navigate(`/company/interview/${interview.id}`)
                      }
                    >
                      <div className="flex justify-between items-start">
                        <div className="flex items-center">
                          {renderInterviewIcon(interview.type)}
                          <div className="ml-3">
                            <h4 className="font-medium text-gray-900">
                              {interview.name}
                            </h4>
                            <p className="text-sm text-gray-600">
                              {interview.position}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center">
                          {renderInterviewStatus(interview.status)}
                          <span className="text-xs ml-1 text-gray-500">
                            {interview.status}
                          </span>
                        </div>
                      </div>
                      <div className="mt-2 flex items-center justify-between">
                        <span className="text-sm text-gray-500 flex items-center">
                          <Clock className="w-3 h-3 mr-1" />
                          {interview.time}
                        </span>
                        <span className="text-xs bg-blue-50 text-blue-600 px-2 py-0.5 rounded">
                          {interview.type}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="px-6 py-4 bg-gradient-to-r from-blue-50 to-blue-100 flex justify-between items-center">
                  <div>
                    <p className="text-sm font-medium text-blue-600">
                      Next interview in 45 minutes
                    </p>
                    <p className="text-xs text-blue-500">
                      Jane Smith - UX Designer
                    </p>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    className="border-blue-300 text-blue-600 hover:bg-blue-200 hover:border-blue-400"
                  >
                    Join
                  </Button>
                </div>
              </Card> */}
            </motion.div>
          </div>
        </div>
      </main>
    </DashboardLayout>
  );
}
