from services.retrieval_service import retrieve_evidence


def map_obligations(obligations):

    mapped = []

    for obligation in obligations:

        evidence = retrieve_evidence(
            obligation,
            top_k=2
        )

        mapped.append({
            "obligation": obligation,
            "evidence": evidence
        })

    return mapped