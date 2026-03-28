FROM httpd:2.4-alpine

COPY --chmod=644 index.html /usr/local/apache2/htdocs/
COPY --chmod=644 admin.html /usr/local/apache2/htdocs/
COPY httpd.conf /usr/local/apache2/conf/httpd.conf
COPY docker-entrypoint.sh /docker-entrypoint.sh

RUN chmod +x /docker-entrypoint.sh

EXPOSE 80

ENTRYPOINT ["/docker-entrypoint.sh"]
