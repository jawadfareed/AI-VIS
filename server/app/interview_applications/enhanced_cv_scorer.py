import re
import numpy as np
import logging

logger = logging.getLogger(__name__)

# Try to import sklearn, but make it optional for ultra-light deployments
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("sklearn not available - enhanced scoring will be limited")

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMER_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMER_AVAILABLE = False
    logger.warning("sentence-transformers not available. Install with: pip install sentence-transformers")


class EnhancedCVScorer:
    JOB_TYPE_WEIGHTS = {
        'technical': {
            'skills_weight': 0.40,
            'semantic_weight': 0.25,
            'experience_weight': 0.20,
            'education_weight': 0.10,
            'keywords_weight': 0.05
        },
        'creative': {
            'skills_weight': 0.30,
            'semantic_weight': 0.30,
            'experience_weight': 0.20,
            'education_weight': 0.05,
            'keywords_weight': 0.15
        },
        'management': {
            'skills_weight': 0.25,
            'semantic_weight': 0.20,
            'experience_weight': 0.35,
            'education_weight': 0.15,
            'keywords_weight': 0.05
        },
        'sales': {
            'skills_weight': 0.25,
            'semantic_weight': 0.25,
            'experience_weight': 0.30,
            'education_weight': 0.05,
            'keywords_weight': 0.15
        },
        'default': {
            'skills_weight': 0.30,
            'semantic_weight': 0.25,
            'experience_weight': 0.25,
            'education_weight': 0.10,
            'keywords_weight': 0.10
        }
    }
    
    def __init__(self, job_type='default'):
        """
        Initialize the CV scorer
        
        Args:
            job_type: Type of job for customized scoring weights
                     Options: 'technical', 'creative', 'management', 'sales', 'default'
        """
        self.job_type = job_type if job_type in self.JOB_TYPE_WEIGHTS else 'default'
        self.weights = self.JOB_TYPE_WEIGHTS[self.job_type]
        
        # Initialize TF-IDF vectorizer if sklearn is available
        if SKLEARN_AVAILABLE:
            self.tfidf_vectorizer = TfidfVectorizer(
                stop_words='english',
                ngram_range=(1, 2),  # Include bigrams
                max_features=1000
            )
        else:
            self.tfidf_vectorizer = None
            logger.warning("sklearn not available - TF-IDF similarity will use fallback")
        
        # Initialize sentence transformer if available
        self.semantic_model = None
        if SENTENCE_TRANSFORMER_AVAILABLE:
            try:
                self.semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info("Sentence transformer loaded successfully")
            except Exception as e:
                logger.warning(f"Could not load sentence transformer: {e}")
    
    def preprocess_text(self, text):
        """Clean and normalize text for processing"""
        if not text:
            return ""
        # Convert to lowercase
        text = str(text).lower()
        # Remove special characters but keep spaces and newlines
        text = re.sub(r'[^\w\s\n]', ' ', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def calculate_semantic_similarity(self, cv_text, job_text):
        """
        Calculate semantic similarity using sentence transformers
        
        Returns:
            float: Similarity score between 0 and 100
        """
        if not self.semantic_model or not cv_text or not job_text:
            return 0.0
        
        try:
            # Encode texts
            cv_embedding = self.semantic_model.encode(cv_text, convert_to_tensor=False)
            job_embedding = self.semantic_model.encode(job_text, convert_to_tensor=False)
            
            # Calculate cosine similarity
            similarity = np.dot(cv_embedding, job_embedding) / (
                np.linalg.norm(cv_embedding) * np.linalg.norm(job_embedding)
            )
            
            return float(similarity * 100)
        except Exception as e:
            logger.error(f"Error in semantic similarity calculation: {e}")
            return 0.0
    
    def calculate_tfidf_similarity(self, cv_text, job_text):
        """
        Calculate TF-IDF based similarity
        
        Returns:
            float: Similarity score between 0 and 100
        """
        if not cv_text or not job_text:
            return 0.0
        
        if not SKLEARN_AVAILABLE or self.tfidf_vectorizer is None:
            # Fallback: Simple word overlap similarity
            cv_text = self.preprocess_text(cv_text)
            job_text = self.preprocess_text(job_text)
            cv_words = set(cv_text.split())
            job_words = set(job_text.split())
            
            if len(job_words) == 0:
                return 0.0
            
            common_words = cv_words.intersection(job_words)
            similarity = (len(common_words) / len(job_words)) * 100
            return float(min(100, similarity))
        
        try:
            cv_text = self.preprocess_text(cv_text)
            job_text = self.preprocess_text(job_text)
            
            # Create TF-IDF matrix
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([cv_text, job_text])
            
            # Calculate cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            return float(similarity * 100)
        except Exception as e:
            logger.error(f"Error in TF-IDF similarity calculation: {e}")
            return 0.0
    
    def extract_skills_from_text(self, text):
        """Extract skills from text using comprehensive keyword list"""
        if not text:
            return set()
        
        text_lower = text.lower()
        
        # Comprehensive skills database
        all_skills = [
            # Programming Languages
            'python', 'java', 'javascript', 'typescript', 'c\\+\\+', 'c#', 'ruby', 'php',
            'golang', 'go', 'swift', 'kotlin', 'rust', 'scala', 'perl', 'r',
            'matlab', 'shell', 'bash', 'powershell', 'vba', 'dart', 'elixir',
            
            # Web Technologies
            'html', 'css', 'sass', 'less', 'react', 'angular', 'vue', 'svelte',
            'next\\.?js', 'nuxt', 'gatsby', 'jquery', 'bootstrap', 'tailwind',
            'material-ui', 'webpack', 'vite', 'babel', 'redux', 'mobx',
            
            # Backend Frameworks
            'django', 'flask', 'fastapi', 'spring', 'spring boot', 'express',
            'node\\.?js', 'laravel', 'symfony', 'asp\\.net', '\\.net core',
            'ruby on rails', 'rails', 'phoenix', 'struts', 'play framework',
            
            # Databases
            'sql', 'mysql', 'postgresql', 'postgres', 'oracle', 'sql server',
            'mongodb', 'cassandra', 'redis', 'elasticsearch', 'dynamodb',
            'firestore', 'couchdb', 'neo4j', 'mariadb', 'sqlite',
            
            # Cloud & DevOps
            'aws', 'azure', 'gcp', 'google cloud', 'docker', 'kubernetes', 'k8s',
            'jenkins', 'gitlab ci', 'github actions', 'travis', 'circleci',
            'terraform', 'ansible', 'chef', 'puppet', 'vagrant', 'ci/cd',
            'devops', 'cloudformation', 'serverless', 'lambda', 'ecs', 'eks',
            
            # Data Science & ML
            'machine learning', 'deep learning', 'ai', 'artificial intelligence',
            'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy',
            'scipy', 'nltk', 'spacy', 'huggingface', 'transformers', 'bert',
            'gpt', 'llm', 'nlp', 'computer vision', 'opencv', 'yolo',
            'data science', 'data analysis', 'statistics', 'r', 'jupyter',
            
            # Big Data
            'hadoop', 'spark', 'kafka', 'airflow', 'databricks', 'snowflake',
            'hive', 'pig', 'flink', 'storm', 'etl', 'data pipeline',
            
            # Mobile
            'ios', 'android', 'react native', 'flutter', 'xamarin', 'ionic',
            'swift', 'kotlin', 'objective-c', 'mobile development',
            
            # Testing & QA
            'selenium', 'cypress', 'jest', 'mocha', 'junit', 'pytest',
            'testng', 'cucumber', 'jasmine', 'karma', 'testing', 'qa',
            'test automation', 'tdd', 'bdd', 'unit testing', 'integration testing',
            
            # Tools & Platforms
            'git', 'github', 'gitlab', 'bitbucket', 'jira', 'confluence',
            'slack', 'teams', 'notion', 'figma', 'sketch', 'adobe xd',
            'photoshop', 'illustrator', 'indesign', 'premiere', 'after effects',
            
            # Methodologies
            'agile', 'scrum', 'kanban', 'lean', 'waterfall', 'safe',
            'extreme programming', 'xp', 'continuous integration',
            'continuous deployment', 'continuous delivery',
            
            # APIs & Protocols
            'rest', 'rest api', 'restful', 'graphql', 'soap', 'grpc',
            'websocket', 'http', 'https', 'tcp/ip', 'oauth', 'jwt', 'saml',
            
            # Soft Skills
            'leadership', 'communication', 'teamwork', 'problem solving',
            'critical thinking', 'time management', 'project management',
            'strategic thinking', 'analytical', 'creative', 'innovation',
            'collaboration', 'mentoring', 'coaching', 'public speaking',
            
            # Business & Domain
            'finance', 'accounting', 'marketing', 'sales', 'crm', 'erp',
            'e-commerce', 'retail', 'healthcare', 'fintech', 'edtech',
            'saas', 'b2b', 'b2c', 'product management', 'business analysis',
            'data analytics', 'tableau', 'power bi', 'looker', 'metabase',
            
            # Security
            'cybersecurity', 'security', 'penetration testing', 'encryption',
            'ssl', 'tls', 'owasp', 'vulnerability', 'compliance', 'gdpr',
            'hipaa', 'soc 2', 'iso 27001', 'firewall', 'vpn',
            
            # Operating Systems
            'linux', 'unix', 'windows', 'macos', 'ubuntu', 'centos', 'debian',
            'red hat', 'fedora', 'system administration', 'bash scripting',
            
            # Other Technologies
            'blockchain', 'cryptocurrency', 'ethereum', 'solidity', 'smart contracts',
            'iot', 'edge computing', 'microservices', 'monolith', 'soa',
            'architecture', 'design patterns', 'solid principles', 'clean code'
        ]
        
        # Extract skills using word boundaries
        found_skills = set()
        for skill in all_skills:
            pattern = r'\b' + re.escape(skill.replace('\\', '')) + r'\b'
            if re.search(pattern, text_lower):
                # Normalize skill name
                normalized = skill.replace('\\', '').replace('\\.', '.')
                found_skills.add(normalized)
        
        return found_skills
    
    def calculate_skills_match(self, cv_skills, job_text):
        """
        Calculate skills matching score
        
        Returns:
            dict: Contains score, matched_skills, missing_skills, and total_required
        """
        # Extract required skills from job description
        required_skills = self.extract_skills_from_text(job_text)
        
        if not required_skills:
            return {
                'score': 100.0,
                'matched_skills': [],
                'missing_skills': [],
                'total_required': 0
            }
        
        # Convert CV skills to set
        cv_skills_set = {skill.lower() for skill in cv_skills} if cv_skills else set()
        
        # Also extract skills from CV text if available
        # (This is redundant if cv_skills is already comprehensive, but provides backup)
        
        # Find matches
        matched_skills = required_skills.intersection(cv_skills_set)
        missing_skills = required_skills - cv_skills_set
        
        # Calculate score
        if len(required_skills) > 0:
            score = (len(matched_skills) / len(required_skills)) * 100
        else:
            score = 100.0
        
        return {
            'score': float(score),
            'matched_skills': sorted(list(matched_skills)),
            'missing_skills': sorted(list(missing_skills)),
            'total_required': len(required_skills)
        }
    
    def calculate_experience_match(self, cv_experience, job_text):
        """
        Calculate experience level matching
        
        Returns:
            dict: Contains score and details
        """
        # Extract required experience from job description
        required_exp = self._extract_required_experience(job_text)
        
        if required_exp is None:
            return {'score': 100.0, 'cv_years': cv_experience, 'required_years': None}
        
        if cv_experience is None:
            return {'score': 50.0, 'cv_years': None, 'required_years': required_exp}
        
        # Calculate score based on experience match
        if cv_experience >= required_exp:
            score = 100.0
        elif cv_experience >= required_exp * 0.7:  # 70% of required
            score = 80.0
        elif cv_experience >= required_exp * 0.5:  # 50% of required
            score = 60.0
        else:
            score = max(40.0, (cv_experience / required_exp) * 100)
        
        return {
            'score': float(score),
            'cv_years': cv_experience,
            'required_years': required_exp
        }
    
    def _extract_required_experience(self, job_text):
        """Extract required years of experience from job description"""
        if not job_text:
            return None
        
        patterns = [
            r'(\d+)\+?\s*(?:years|yrs)(?:\s+of)?\s+(?:experience|exp)',
            r'(?:minimum|at least)\s+(\d+)\+?\s*(?:years|yrs)',
            r'(\d+)-(\d+)\s*(?:years|yrs)'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, job_text.lower())
            for match in matches:
                if match.lastindex >= 1:
                    return int(match.group(1))
        
        return None
    
    def calculate_education_match(self, cv_education, job_text):
        """
        Calculate education requirements matching
        
        Returns:
            dict: Contains score and details
        """
        if not job_text:
            return {'score': 100.0, 'match': True}
        
        job_text_lower = job_text.lower()
        
        # Education level hierarchy
        education_levels = {
            'phd': 5,
            'doctorate': 5,
            'master': 4,
            'mba': 4,
            'bachelor': 3,
            'associate': 2,
            'diploma': 1,
            'high school': 0
        }
        
        # Find required education level
        required_level = 0
        for degree, level in education_levels.items():
            if degree in job_text_lower:
                required_level = max(required_level, level)
        
        # If no specific requirement, give full score
        if required_level == 0:
            return {'score': 100.0, 'match': True, 'required': None}
        
        # Find CV education level
        cv_level = 0
        if cv_education:
            cv_edu_str = ' '.join(cv_education).lower()
            for degree, level in education_levels.items():
                if degree in cv_edu_str:
                    cv_level = max(cv_level, level)
        
        # Calculate score
        if cv_level >= required_level:
            score = 100.0
        elif cv_level == required_level - 1:
            score = 75.0
        elif cv_level == required_level - 2:
            score = 50.0
        else:
            score = 25.0
        
        return {
            'score': float(score),
            'cv_level': cv_level,
            'required_level': required_level,
            'match': cv_level >= required_level
        }
    
    def calculate_keyword_match(self, cv_text, job_text):
        """
        Calculate keyword-based matching for important job-specific terms
        
        Returns:
            float: Match score between 0 and 100
        """
        if not cv_text or not job_text:
            return 0.0
        
        # Extract important keywords from job (nouns, proper nouns)
        job_words = set(re.findall(r'\b[a-z]{3,}\b', job_text.lower()))
        cv_words = set(re.findall(r'\b[a-z]{3,}\b', cv_text.lower()))
        
        # Remove common stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can',
            'has', 'had', 'was', 'been', 'have', 'will', 'would', 'could',
            'should', 'may', 'must', 'our', 'your', 'this', 'that', 'with'
        }
        
        job_words = job_words - stop_words
        cv_words = cv_words - stop_words
        
        if not job_words:
            return 100.0
        
        # Calculate overlap
        matched = job_words.intersection(cv_words)
        score = (len(matched) / len(job_words)) * 100
        
        return float(score)
    
    def calculate_comprehensive_score(self, cv_analysis, job):
        """
        Calculate comprehensive matching score using multiple algorithms
        
        Args:
            cv_analysis: Dictionary containing CV analysis results
            job: Job object with description, requirements, etc.
        
        Returns:
            dict: Detailed scoring breakdown
        """
        cv_text = cv_analysis.get('text', '')
        cv_skills = cv_analysis.get('skills', [])
        cv_experience = cv_analysis.get('experience')
        cv_education = cv_analysis.get('education', [])
        
        # Combine job description and requirements
        job_text = f"{job.description} {job.requirements}"
        
        # Calculate individual scores
        skills_result = self.calculate_skills_match(cv_skills, job_text)
        experience_result = self.calculate_experience_match(cv_experience, job_text)
        education_result = self.calculate_education_match(cv_education, job_text)
        keyword_score = self.calculate_keyword_match(cv_text, job_text)
        
        # Calculate similarity scores
        tfidf_score = self.calculate_tfidf_similarity(cv_text, job_text)
        semantic_score = self.calculate_semantic_similarity(cv_text, job_text)
        
        # If semantic score not available, use TF-IDF as fallback
        if semantic_score == 0.0 and tfidf_score > 0:
            semantic_score = tfidf_score
        
        # Calculate weighted final score
        final_score = (
            self.weights['skills_weight'] * skills_result['score'] +
            self.weights['semantic_weight'] * semantic_score +
            self.weights['experience_weight'] * experience_result['score'] +
            self.weights['education_weight'] * education_result['score'] +
            self.weights['keywords_weight'] * keyword_score
        )
        
        # Cap at 100
        final_score = min(100.0, final_score)
        
        return {
            'final_score': round(final_score, 2),
            'breakdown': {
                'skills': {
                    'score': round(skills_result['score'], 2),
                    'weight': self.weights['skills_weight'],
                    'contribution': round(self.weights['skills_weight'] * skills_result['score'], 2),
                    'matched': skills_result['matched_skills'],
                    'missing': skills_result['missing_skills'],
                    'total_required': skills_result['total_required']
                },
                'semantic_similarity': {
                    'score': round(semantic_score, 2),
                    'weight': self.weights['semantic_weight'],
                    'contribution': round(self.weights['semantic_weight'] * semantic_score, 2)
                },
                'experience': {
                    'score': round(experience_result['score'], 2),
                    'weight': self.weights['experience_weight'],
                    'contribution': round(self.weights['experience_weight'] * experience_result['score'], 2),
                    'cv_years': experience_result.get('cv_years'),
                    'required_years': experience_result.get('required_years')
                },
                'education': {
                    'score': round(education_result['score'], 2),
                    'weight': self.weights['education_weight'],
                    'contribution': round(self.weights['education_weight'] * education_result['score'], 2),
                    'match': education_result.get('match')
                },
                'keywords': {
                    'score': round(keyword_score, 2),
                    'weight': self.weights['keywords_weight'],
                    'contribution': round(self.weights['keywords_weight'] * keyword_score, 2)
                },
                'tfidf_similarity': round(tfidf_score, 2)
            },
            'job_type': self.job_type,
            'weights_used': self.weights
        }

