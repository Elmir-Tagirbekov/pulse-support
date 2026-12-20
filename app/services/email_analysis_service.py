from app.agents.email_analyzer import (
    EmailAnalyzer,
    EmailAnalyzerError
)


class EmailAnalysisService:

    def analyze_email(
        self,
        subject: str,
        body: str
    ) -> dict[str, str]:

        try:
            analyzer = EmailAnalyzer()

            return analyzer.analyze(
                subject=subject,
                body=body
            )

        except EmailAnalyzerError:
            raise

        except Exception as error:
            raise EmailAnalyzerError(
                "An unexpected error occurred in email analysis.",
                status_code=500
            ) from error


email_analysis_service = EmailAnalysisService()