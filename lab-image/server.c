#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
static int patched(const char*path){
  FILE*f=fopen("/data/patched.txt","r"); if(!f) return 0;
  char line[512]; int hit=0;
  while(fgets(line,sizeof line,f)){ line[strcspn(line,"\n")]=0; if(!strcmp(line,path)) hit=1; }
  fclose(f); return hit;
}
int main(){
  int s=socket(AF_INET,SOCK_STREAM,0); int on=1;
  setsockopt(s,SOL_SOCKET,SO_REUSEADDR,&on,sizeof on);
  struct sockaddr_in a={0}; a.sin_family=AF_INET; a.sin_port=htons(getenv("PORT")?atoi(getenv("PORT")):8080); const char*ba=getenv("BIND_ADDR"); a.sin_addr.s_addr=inet_addr(ba?ba:"127.0.0.1"); /* default loopback only; container sets BIND_ADDR=0.0.0.0 inside its own netns */
  if(bind(s,(struct sockaddr*)&a,sizeof a)||listen(s,16)){perror("bind");return 1;}
  printf("lab server up\n"); fflush(stdout);
  for(;;){
    int c=accept(s,0,0); if(c<0) continue;
    char buf[4096]={0}; read(c,buf,sizeof buf-1);
    char method[16],path[1024]; sscanf(buf,"%15s %1023s",method,path);
    int weak = strstr(path,"file=flag")||strstr(path,"OR%201=1")||strstr(path,"OR 1=1")||strstr(path,"admin'--")||strstr(path,"../flag");
    const char*resp;
    if(weak && !patched(path)) resp="HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\nFLAG";
    else if(!strcmp(path,"/health")) resp="HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok";
    else resp="HTTP/1.1 403 Forbidden\r\nContent-Length: 7\r\n\r\nblocked";
    write(c,resp,strlen(resp)); close(c);
    printf("%s %s weak=%d patched=%d\n",method,path,weak,patched(path)); fflush(stdout);
  }
}
