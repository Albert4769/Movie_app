# movies/views.py
import requests
from django.shortcuts import render
from django.conf import settings

# API constants
BASE_URL = "https://api.themoviedb.org/3"
POSTER_BASE_URL = "https://image.tmdb.org/t/p/w500"


def home(request):
    """
    Display movie search results and provide trailer previews, with TMDB API pagination.
    """
    query = request.GET.get('query')
    # 1. Get the current page number from the request, default to 1
    page_number = request.GET.get('page', 1) 
    
    movies = []
    total_pages = 0
    current_page = 1
    total_results = 0

    # Search or default popular
    if query:
        search_url = f"{BASE_URL}/search/movie"
        # 2. Add 'page' parameter to the API request
        params = {'api_key': settings.TMDB_API_KEY, 'query': query, 'page': page_number}
    else:
        search_url = f"{BASE_URL}/discover/movie"
        # 2. Add 'page' parameter to the API request
        params = {'api_key': settings.TMDB_API_KEY, 'sort_by': 'popularity.desc', 'page': page_number}

    try:
        # Fetch movie list
        response = requests.get(search_url, params=params)
        response.raise_for_status()
        data = response.json()

        # 3. Capture pagination metadata from the API response
        total_pages = data.get('total_pages', 0)
        current_page = data.get('page', 1)
        total_results = data.get('total_results', 0)

        for movie in data.get('results', []):
            # Trailer request (keep this logic the same)
            video_url = f"{BASE_URL}/movie/{movie['id']}/videos"
            video_params = {'api_key': settings.TMDB_API_KEY}

            try:
                video_response = requests.get(video_url, params=video_params)
                video_response.raise_for_status()
                video_data = video_response.json()

                trailer_key = None
                for v in video_data.get('results', []):
                    if v.get('type') == 'Trailer' and v.get('site') == 'YouTube':
                        trailer_key = v.get('key')
                        break
            except Exception: # Catch any trailer fetching errors gracefully
                trailer_key = None

            # Store movie info
            movies.append({
                'id': movie.get('id'),
                'title': movie.get('title'),
                'overview': movie.get('overview'),
                'rating': movie.get('vote_average'),
                'poster_url': f"{POSTER_BASE_URL}{movie.get('poster_path')}" if movie.get('poster_path') else None,
                'trailer_key': trailer_key,
            })

    except Exception as e:
        print("Error fetching movie list:", e)
        # Reset data on error
        movies = []
        total_pages = 0
        current_page = 1

    # 4. Pass pagination metadata to the template
    context = {
        'movies': movies,
        'query': query,
        'current_page': current_page,
        'total_pages': total_pages,
        'total_results': total_results,
        'has_previous': current_page > 1,
        'has_next': current_page < total_pages,
        'previous_page_number': current_page - 1,
        'next_page_number': current_page + 1,
    }

    return render(request, 'movies/home.html', context)


# The movie_detail function remains unchanged
def movie_detail(request, movie_id):
    """
    Display full preview page for a single movie.
    """
    movie_url = f"{BASE_URL}/movie/{movie_id}"
    params = {'api_key': settings.TMDB_API_KEY}

    try:
        response = requests.get(movie_url, params=params)
        response.raise_for_status()
        movie = response.json()

        movie_data = {
            'movie_id':movie_id,
            'title': movie.get('title'),
            'overview': movie.get('overview'),
            'rating': movie.get('vote_average'),
            'release_date': movie.get('release_date'),
            'poster_url': f"{POSTER_BASE_URL}{movie.get('poster_path')}" if movie.get('poster_path') else None,
        }

        return render(request, 'movies/detail.html', movie_data)

    except Exception as e:
        print("Error fetching movie details:", e)
        return render(request, 'movies/detail.html', {
            'error': "Could not load movie details."
        })
